"""Read WEAP records (EditorID, model, animation type, flags) out of Fallout New Vegas plugins."""
import struct, zlib

ANIM = ['HandToHand', 'Melee1Hand', 'Melee2Hand', 'Pistol', 'PistolEnergy', 'Rifle', 'RifleAuto',
        'RifleEnergy', 'Handle', 'Launcher', 'GrenadeThrow', 'LandMine', 'MineDrop', 'Thrown']

def subrecords(d):
    p, big = 0, None
    while p + 6 <= len(d):
        t = d[p:p + 4]; n, = struct.unpack_from('<H', d, p + 4); p += 6
        if big is not None: n, big = big, None
        if t == b'XXXX':
            big, = struct.unpack_from('<I', d, p); p += n; continue
        yield t, d[p:p + n]; p += n

def weapons(path):
    data = open(path, 'rb').read()
    out = {}
    def scan(p, end):
        while p < end:
            t = data[p:p + 4]
            if t == b'GRUP':
                size, = struct.unpack_from('<I', data, p + 4)
                label = data[p + 8:p + 12]; gtype, = struct.unpack_from('<i', data, p + 12)
                if gtype != 0 or label == b'WEAP':
                    scan(p + 24, p + size)
                p += size
            else:
                size, flags, fid = struct.unpack_from('<III', data, p + 4)
                body = data[p + 24:p + 24 + size]
                if t == b'WEAP' and not flags & 0x20:
                    if flags & 0x40000: body = zlib.decompress(body[4:])
                    rec = {'formid': fid, 'flags': flags}
                    for st, sd in subrecords(body):
                        if st == b'EDID': rec['edid'] = sd.rstrip(b'\0').decode('cp1252')
                        elif st == b'MODL': rec['model'] = sd.rstrip(b'\0').decode('cp1252')
                        elif st == b'FULL': rec['name'] = sd.rstrip(b'\0').decode('cp1252', 'replace')
                        elif st == b'DNAM' and len(sd) >= 13:
                            rec['anim'], = struct.unpack_from('<I', sd, 0); rec['dflags'] = sd[12]
                    out[fid & 0x00FFFFFF, path] = rec
                p += 24 + size
    # skip the TES4 header record
    hsize, = struct.unpack_from('<I', data, 4)
    scan(24 + hsize, len(data))
    return out

if __name__ == '__main__':
    import sys, collections
    w = weapons(sys.argv[1])
    print(len(w))
    c = collections.Counter(ANIM[r.get('anim', 0)] if r.get('anim', 0) < len(ANIM) else r.get('anim') for r in w.values())
    print(c)
    for r in list(w.values())[:8]: print(r)


# ---------------------------------------------------------------- 1st-person models (WEAP WNAM -> STAT MODL)
def _masters(data):
    hsize, = struct.unpack_from('<I', data, 4)
    return [sd.rstrip(b'\0').decode('cp1252').lower() for st, sd in subrecords(data[24:24 + hsize]) if st == b'MAST']

def records(path, wanted):
    """{(origin plugin, form index): (type, {sub: data})} for the record types in wanted; also returns this plugin's masters"""
    import os
    data = open(path, 'rb').read()
    me = os.path.basename(path).lower()
    masters = _masters(data)
    def origin(fid):
        k = fid >> 24
        return (masters[k] if k < len(masters) else me, fid & 0x00FFFFFF)
    out = {}
    def scan(p, end):
        while p < end:
            t = data[p:p + 4]
            if t == b'GRUP':
                size, = struct.unpack_from('<I', data, p + 4)
                label = data[p + 8:p + 12]; gtype, = struct.unpack_from('<i', data, p + 12)
                if gtype != 0 or label in wanted: scan(p + 24, p + size)
                p += size
            else:
                size, flags, fid = struct.unpack_from('<III', data, p + 4)
                if t in wanted and not flags & 0x20:
                    body = data[p + 24:p + 24 + size]
                    if flags & 0x40000: body = zlib.decompress(body[4:])
                    subs = {}
                    for st, sd in subrecords(body): subs.setdefault(st, sd)
                    out[origin(fid)] = (t, subs)
                p += 24 + size
    hsize, = struct.unpack_from('<I', data, 4)
    scan(24 + hsize, len(data))
    return out, origin

def first_person_models(paths):
    """{weapon EditorID: 1st-person model path} over the given plugins (later plugins win)"""
    stat, weap = {}, {}
    for path in paths:
        recs, origin = records(path, {b'STAT', b'WEAP'})
        for key, (t, subs) in recs.items():
            if t == b'STAT' and b'MODL' in subs:
                stat[key] = subs[b'MODL'].rstrip(b'\0').decode('cp1252')
            elif t == b'WEAP' and b'EDID' in subs and b'WNAM' in subs:
                fid, = struct.unpack_from('<I', subs[b'WNAM'], 0)
                weap[subs[b'EDID'].rstrip(b'\0').decode('cp1252')] = origin(fid)
    return {e: stat[k] for e, k in weap.items() if k in stat}
