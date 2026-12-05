"""S.A.C.K.: which script blocks do the containers of the load order have?

1. Reads the block type numbers from the game's own compiled scripts (SCDA) next to their source (SCTX), so the
   number of each "Begin <block>" is taken from real data, not from memory.
2. Counts the containers (CONT, the winning record of the load order) with a script, by the blocks of that script.

Run:  python3 tools/sack/script_blocks.py [MO2 profile]
"""
import os, re, struct, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'item_icons'))
import loadorder, itemcat          # noqa: E402

def blocks(scda):
    """block type numbers of a compiled script, in order (JIP's ScriptBlockIterator)"""
    out, p = [], 4
    if len(scda) < 8 or struct.unpack_from('<I', scda, 0)[0] != 0x1D: return out
    while p + 8 <= len(scda):
        op, size = struct.unpack_from('<HH', scda, p)
        if op != 0x10: break
        btype, blen = struct.unpack_from('<HH', scda, p + 4)
        out.append(btype)
        p = p + size + blen                           # the End of this block (as JIP's iterator counts it)
        if p + 4 <= len(scda) and struct.unpack_from('<I', scda, p)[0] == 0x11: p += 4
        else: break
    return out

BEGIN = re.compile(r'^\s*begin\s+(\w+)', re.I | re.M)

def main():
    import batch as wbatch
    game = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'game'))
    prof = sys.argv[1] if len(sys.argv) > 1 else re.search(
        r'selected_profile=@ByteArray\((.*)\)',
        open(os.path.join(game, 'ModOrganizer.ini'), encoding='utf-8', errors='replace').read()).group(1)
    src = loadorder.MO2(game, prof, wbatch.find_data())
    scripts, conts, names = {}, {}, collections.defaultdict(collections.Counter)
    for p in src.plugins:
        path = src.plugin_paths.get(p.lower())
        if not path: continue
        try: recs, origin = itemcat.records(path, {b'SCPT', b'CONT'})
        except Exception as ex:
            print('  not read: %s %r' % (p, ex)); continue
        for key, (t, subs, flags) in recs.items():
            if t == b'SCPT':
                scda, sctx = subs.get(b'SCDA', b''), subs.get(b'SCTX', b'').decode('cp1252', 'replace')
                b = blocks(scda)
                src_names = BEGIN.findall(sctx)
                if len(src_names) == len(b):
                    for n, num in zip(src_names, b): names[num][n.lower()] += 1
                scripts[key] = (b, subs.get(b'EDID', b'').rstrip(b'\0').decode('cp1252'), p)
            else:
                scri = subs.get(b'SCRI')
                fid = struct.unpack_from('<I', scri, 0)[0] if scri and len(scri) >= 4 else 0
                conts[key] = (origin(fid) if fid else None, subs.get(b'EDID', b'').rstrip(b'\0').decode('cp1252'), p)
    print('block numbers seen in compiled scripts:')
    num_name = {}
    for num in sorted(names):
        n, c = names[num].most_common(1)[0]
        num_name[num] = n
        print('  %3d  0x%02X  %-26s (%d scripts)' % (num, num, n, sum(names[num].values())))
    total = len(conts)
    scripted = [(k, v) for k, v in conts.items() if v[0]]
    print('\ncontainers: %d, with a script: %d' % (total, len(scripted)))
    by_block = collections.Counter()
    by_script = collections.Counter()
    missing = 0
    for k, (sk, edid, p) in scripted:
        s = scripts.get(sk)
        if not s: missing += 1; continue
        for num in set(s[0]): by_block[num_name.get(num, str(num))] += 1
        by_script[(s[1], tuple(sorted(set(num_name.get(n, str(n)) for n in s[0]))))] += 1
    print('containers by the blocks their script has (one container can count in several):')
    for n, c in by_block.most_common(): print('  %-26s %d' % (n, c))
    if missing: print('  (script not found: %d)' % missing)
    act = {'onactivate', 'onopen', 'onclose'}
    risky = sum(c for (e, bl), c in by_script.items() if act & set(bl))
    print('\nscripted containers WITHOUT OnActivate / OnOpen / OnClose: %d of %d' % (len(scripted) - missing - risky, len(scripted)))
    print('\nmost used container scripts:')
    for (e, bl), c in by_script.most_common(40): print('  %4d  %-40s %s' % (c, e, ', '.join(bl)))

if __name__ == '__main__':
    main()
