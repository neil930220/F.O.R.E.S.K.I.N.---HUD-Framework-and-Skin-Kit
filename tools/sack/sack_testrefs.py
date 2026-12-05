"""S.A.C.K. test helper: placed scripted containers of the load order, what S.A.C.K. 1.0.1 should do with each
(grid / game, by Scripted.gek's rules read from the compiled script), and the console line to get there.

Run:  python3 tools/sack/sack_testrefs.py [MO2 profile]
"""
import os, re, struct, sys, zlib, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'item_icons'))
import loadorder                   # noqa: E402

ACTIVATE, SHOWMSG, ISACTION, GETACTION, MBXALT = 0x100D, 0x1059, 0x1069, 0x10CD, 0x2826

def blocks(scda):
    """{block type: bytes of its statements}"""
    out, p = {}, 4
    if len(scda) < 8 or struct.unpack_from('<I', scda, 0)[0] != 0x1D: return out
    while p + 8 <= len(scda):
        op, size = struct.unpack_from('<HH', scda, p)
        if op != 0x10: break
        btype, blen = struct.unpack_from('<HH', scda, p + 4)
        end = p + size + blen
        out[btype] = out.get(btype, b'') + scda[p + 4 + size:end]
        p = end + 4
    return out

def has(code, op):
    """a call of op in these statements (a byte search - a prediction, not the game's own parse)"""
    return struct.pack('<H', op) in code

def verdict(bl):
    if 35 in bl: return 'game', 'destructible'
    a, g = bl.get(2), bl.get(0)
    if a is None and g is None: return 'grid', 'no OnActivate / GameMode'
    for code in (a or b'', g or b''):
        if has(code, SHOWMSG) or has(code, MBXALT): return 'game', 'message box'
    if a is not None:
        if not has(a, ACTIVATE): return 'game', 'OnActivate without Activate'
        if g is not None and (has(a, ISACTION) or has(a, GETACTION)): return 'game', 'GameMode + activator check'
        return 'grid', 'OnActivate run by S.A.C.K.' + (' + OnOpen' if 31 in bl else '') + (' + OnClose' if 32 in bl else '')
    return 'grid', 'GameMode only' + (' + OnOpen' if 31 in bl else '') + (' + OnClose' if 32 in bl else '')

def scan(path, plugin_index, conts, scripts, refs, cells):
    data = open(path, 'rb').read()
    hsize, = struct.unpack_from('<I', data, 4)
    masters = []
    p, end = 24, 24 + hsize
    while p < end:
        st = data[p:p + 4]; sz, = struct.unpack_from('<H', data, p + 4)
        if st == b'MAST': masters.append(data[p + 6:p + 6 + sz].rstrip(b'\0').decode('cp1252').lower())
        p += 6 + sz
    me = os.path.basename(path).lower()
    def origin(fid):
        k = fid >> 24
        return (masters[k] if k < len(masters) else me, fid & 0xFFFFFF)
    def subs(body):
        q, out = 0, {}
        while q + 6 <= len(body):
            st = body[q:q + 4]; sz, = struct.unpack_from('<H', body, q + 4)
            out.setdefault(st, body[q + 6:q + 6 + sz]); q += 6 + sz
        return out
    def walk(p, end, cell):
        while p < end:
            t = data[p:p + 4]
            if t == b'GRUP':
                size, = struct.unpack_from('<I', data, p + 4)
                label, gtype = struct.unpack_from('<Ii', data, p + 8)
                c = origin(label) if gtype in (6, 8, 9) else cell
                walk(p + 24, p + size, c)
                p += size
                continue
            size, flags, fid = struct.unpack_from('<III', data, p + 4)
            if t in (b'SCPT', b'CONT', b'REFR', b'CELL') and not flags & 0x20:
                body = data[p + 24:p + 24 + size]
                if flags & 0x40000:
                    try: body = zlib.decompress(body[4:])
                    except Exception: body = b''
                s = subs(body)
                key = origin(fid)
                edid = s.get(b'EDID', b'').rstrip(b'\0').decode('cp1252', 'replace')
                if t == b'SCPT': scripts[key] = (edid, blocks(s.get(b'SCDA', b'')))
                elif t == b'CONT':
                    sc = s.get(b'SCRI')
                    conts[key] = (edid, origin(struct.unpack_from('<I', sc, 0)[0]) if sc and len(sc) >= 4 else None)
                elif t == b'CELL':
                    cells[key] = edid or s.get(b'FULL', b'').rstrip(b'\0').decode('cp1252', 'replace')
                elif t == b'REFR' and b'NAME' in s:
                    base = origin(struct.unpack_from('<I', s[b'NAME'], 0)[0])
                    locked = b'XLOC' in s
                    refs[key] = (base, cell, locked)
            p += 24 + size
    walk(24 + hsize, len(data), None)

def main():
    import batch as wbatch
    game = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'game'))
    prof = sys.argv[1] if len(sys.argv) > 1 else re.search(
        r'selected_profile=@ByteArray\((.*)\)',
        open(os.path.join(game, 'ModOrganizer.ini'), encoding='utf-8', errors='replace').read()).group(1)
    src = loadorder.MO2(game, prof, wbatch.find_data())
    order = [p.lower() for p in src.plugins]
    conts, scripts, refs, cells = {}, {}, {}, {}
    for i, p in enumerate(src.plugins):
        path = src.plugin_paths.get(p.lower())
        if not path: continue
        # placed containers are almost all in the masters; the big esps take long - only the .esm files
        if not p.lower().endswith('.esm'): continue
        try: scan(path, i, conts, scripts, refs, cells)
        except Exception as ex: print('  not read: %s %r' % (p, ex))
    rows = collections.defaultdict(list)
    for rk, (base, cell, locked) in refs.items():
        c = conts.get(base)
        if not c or not c[1]: continue
        s = scripts.get(c[1])
        if not s: continue
        v, why = verdict(s[1])
        if locked: v, why = 'game', 'locked'
        idx = order.index(rk[0]) if rk[0] in order else -1
        refid = '%02X%06X' % (idx, rk[1]) if idx >= 0 else '??%06X' % rk[1]
        rows[(s[0], v, why)].append((refid, cells.get(cell, '?') if cell else '?'))
    print('Console: coc <cell> first (a placed thing exists only while its cell is loaded), then player.moveto <ref>.')
    print('%-38s %-5s %-36s %s' % ('script', 'gets', 'why', 'try'))
    for (sn, v, why), L in sorted(rows.items(), key=lambda x: (x[0][1], x[0][0])):
        refid, cell = L[0]
        print('%-38s %-5s %-36s coc %s ; player.moveto %s%s' % (sn[:38], v, why[:36], cell[:30] or '(exterior)', refid,
                                                             '  +%d more' % (len(L) - 1) if len(L) > 1 else ''))

if __name__ == '__main__':
    main()
