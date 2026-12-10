"""Read-only: collect ALCH / SPEL / MGEF records over the active MO2 profile's load order (later plugin wins)
and dump them as JSON for the LIMB icon list."""
import os, struct, zlib, json, sys

GAME = '/mnt/win-extra2/fallout_nuclear_sunset/game'
PROFILE = sys.argv[1] if len(sys.argv) > 1 else 'M - Vegas Shaders Test'
STOCK = os.path.join(GAME, '[NoDelete] Stock New Vegas', 'Data')
OUT = sys.argv[2]

prof = os.path.join(GAME, 'profiles', PROFILE)
mods = [l[1:].rstrip('\r\n') for l in open(os.path.join(prof, 'modlist.txt'), encoding='utf-8', errors='replace') if l.startswith('+')]
plugins = []
for l in open(os.path.join(prof, 'plugins.txt'), encoding='utf-8', errors='replace'):
    l = l.strip()
    if l and not l.startswith('#'): plugins.append(l.lstrip('*'))
paths = {}
for r in [STOCK] + [os.path.join(GAME, 'mods', m) for m in reversed(mods)]:
    if not os.path.isdir(r): continue
    for f in os.listdir(r):
        if f.lower().endswith(('.esm', '.esp')): paths[f.lower()] = os.path.join(r, f)

def subrecords(d):
    p, big = 0, None
    while p + 6 <= len(d):
        t = d[p:p + 4]; n, = struct.unpack_from('<H', d, p + 4); p += 6
        if big is not None: n, big = big, None
        if t == b'XXXX':
            big, = struct.unpack_from('<I', d, p); p += n; continue
        yield t, d[p:p + n]; p += n

WANT = {b'ALCH', b'SPEL', b'MGEF'}
db = {}          # (origin plugin, index) -> rec
def s(b): return b.rstrip(b'\0').decode('cp1252', 'replace')

for pl in plugins:
    path = paths.get(pl.lower())
    if not path: print('missing', pl); continue
    data = open(path, 'rb').read()
    hsize, = struct.unpack_from('<I', data, 4)
    masters = [s(sd).lower() for st, sd in subrecords(data[24:24 + hsize]) if st == b'MAST']
    me = pl.lower()
    def origin(fid):
        k = fid >> 24
        return '%s:%06X' % (masters[k] if k < len(masters) else me, fid & 0xFFFFFF)
    def scan(p, end):
        while p < end:
            t = data[p:p + 4]
            if t == b'GRUP':
                size, = struct.unpack_from('<I', data, p + 4)
                label = data[p + 8:p + 12]; gtype, = struct.unpack_from('<i', data, p + 12)
                if gtype == 0 and label in WANT: scan(p + 24, p + size)
                p += size
            else:
                size, flags, fid = struct.unpack_from('<III', data, p + 4)
                if t in WANT and not flags & 0x20:
                    body = data[p + 24:p + 24 + size]
                    if flags & 0x40000: body = zlib.decompress(body[4:])
                    rec = {'type': t.decode(), 'plugin': pl, 'effects': []}
                    for st, sd in subrecords(body):
                        if st == b'EDID': rec['edid'] = s(sd)
                        elif st == b'FULL': rec['name'] = s(sd)
                        elif st == b'ICON': rec['icon'] = s(sd)
                        elif st == b'EFID': rec['effects'].append({'mgef': origin(struct.unpack_from('<I', sd)[0])})
                        elif st == b'EFIT' and rec['effects'] and len(sd) >= 20:
                            mag, area, dur, typ, av = struct.unpack_from('<IIIIi', sd)
                            rec['effects'][-1].update(mag=mag, dur=dur, av=av)
                        elif st == b'ENIT' and t == b'ALCH' and len(sd) >= 16:
                            val, fl = struct.unpack_from('<iB', sd); wd, = struct.unpack_from('<I', sd, 8)
                            rec.update(value=val, aflags=fl, withdrawal=origin(wd) if wd else None,
                                       addict=struct.unpack_from('<f', sd, 12)[0])
                        elif st == b'ETYP': rec['etyp'], = struct.unpack_from('<i', sd)
                        elif st == b'SPIT' and len(sd) >= 4: rec['spit'], = struct.unpack_from('<I', sd)
                        elif st == b'DATA' and t == b'MGEF' and len(sd) >= 72:
                            rec['mflags'], = struct.unpack_from('<I', sd)
                            rec['arch'], rec['mav'] = struct.unpack_from('<Ii', sd, 64)
                    db[origin(fid)] = rec
                p += 24 + size
    scan(24 + hsize, len(data))
json.dump(db, open(OUT, 'w'), indent=0)
print(len(db), 'records from', len(plugins), 'plugins')
