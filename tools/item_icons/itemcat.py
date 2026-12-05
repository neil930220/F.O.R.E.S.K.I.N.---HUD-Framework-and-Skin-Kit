"""S.A.C.K. item colour category (EFT's cell colours), worked out from a plugin record. Written into the index as the
fourth field: EditorID=<picture>,<across>,<down>,<category>. Fill.gek tints a found item's cell with it.
  0 default (dark)  food and drink, armour and clothing, anything else
  1 blue            weapon mods, keys, ordinary misc items (junk, parts, tools)
  2 yellow          ammo, notes and books (intel), quest items
  3 black           guns (every weapon that is not melee, unarmed or thrown)
  4 grey            melee, unarmed, grenades, mines, thrown weapons, caravan cards
  5 orange          medicine and chems (an ingestible that is not food)
  6 violet          valuable misc items (worth 150 caps or more)
  7 green           money (caps, casino chips, currency)
ItemCat.gek works out the same in game for items that are not in the index (only from what the game tells a script:
an unindexed ingestible stays default)."""
import struct, zlib

CATS = ['default', 'blue', 'yellow', 'black', 'grey', 'orange', 'violet', 'green', 'red']
QUEST = 0x400                                  # record header flag "quest item" on inventory objects
VALUABLE = 150
MELEE_ANIMS = {0, 1, 2, 10, 11, 12, 13}        # hand to hand, melee 1 / 2 hand, grenade, land mine, mine drop, thrown
MONEY_EDIDS = {'caps001'}

def category(t, subs, flags=0):
    """t: record type (bytes or str), subs: {b'EDID': ..., ...} (first of each), flags: the record header flags"""
    t = t.decode() if isinstance(t, bytes) else t
    edid = subs.get(b'EDID', b'').rstrip(b'\0').decode('cp1252', 'replace').lower()
    if edid in MONEY_EDIDS or t in ('CMNY', 'CHIP'): return 7
    if flags & QUEST: return 2
    if t == 'AMMO' or t in ('NOTE', 'BOOK'): return 2
    if t == 'WEAP':
        d = subs.get(b'DNAM', b'')
        anim = struct.unpack_from('<I', d, 0)[0] if len(d) >= 4 else 3
        return 4 if anim in MELEE_ANIMS else 3
    if t == 'ALCH':
        # equipment type (ETYP): 10 chems, 11 stimpak, 12 food, 13 alcohol; old records lean on ENIT's food flag (0x2)
        et = subs.get(b'ETYP', b'')
        et = struct.unpack_from('<i', et, 0)[0] if len(et) >= 4 else -1
        e = subs.get(b'ENIT', b'')
        fl = e[4] if len(e) >= 5 else 0
        if et in (12, 13) or fl & 0x2: return 0
        if et in (10, 11) or fl & 0x4: return 5
        return 0
    if t in ('IMOD', 'KEYM'): return 1
    if t == 'CCRD': return 4
    if t == 'MISC':
        d = subs.get(b'DATA', b'')
        value = struct.unpack_from('<i', d, 0)[0] if len(d) >= 4 else 0
        return 6 if value >= VALUABLE else 1
    return 0

def records(path, wanted):
    """esm.records, but each record's header flags are kept too: {(origin plugin, form index): (type, subs, flags)}"""
    import os
    data = open(path, 'rb').read()
    me = os.path.basename(path).lower()
    hsize, = struct.unpack_from('<I', data, 4)
    masters = []
    p, end = 24, 24 + hsize
    while p < end:
        st = data[p:p + 4]; sz, = struct.unpack_from('<H', data, p + 4)
        if st == b'MAST': masters.append(data[p + 6:p + 6 + sz].rstrip(b'\0').decode('cp1252').lower())
        p += 6 + sz
    def origin(fid):
        k = fid >> 24
        return (masters[k] if k < len(masters) else me, fid & 0x00FFFFFF)
    out = {}
    def subrecords(body):
        q, big = 0, None
        while q + 6 <= len(body):
            st = body[q:q + 4]; sz, = struct.unpack_from('<H', body, q + 4)
            if st == b'XXXX':
                big, = struct.unpack_from('<I', body, q + 6); q += 6 + sz; continue
            if big is not None: sz, big = big, None
            yield st, body[q + 6:q + 6 + sz]
            q += 6 + sz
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
                    out[origin(fid)] = (t, subs, flags)
                p += 24 + size
    scan(24 + hsize, len(data))
    return out, origin
