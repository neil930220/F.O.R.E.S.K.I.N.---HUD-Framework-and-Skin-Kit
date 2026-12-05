"""Adds the colour category (itemcat.py) as the 4th field to an existing index without measuring anything again.
  python3 tools/item_icons/addcat.py stock                 sack/config/.../items.ini (FNV + DLC)
  python3 tools/item_icons/addcat.py local [profile]       the dev mod's items_local.ini (the MO2 profile)"""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import count, loadorder, batch as wbatch
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'game'))
if sys.argv[1] == 'stock':
    items = count.items(wbatch.find_data(), wbatch.PLUGINS)
    ini = os.path.join(HERE, '..', '..', 'sack', 'config', 'FORESKIN', 'Addons', 'SACK', 'items.ini')
else:
    prof = sys.argv[2] if len(sys.argv) > 2 else re.search(r'selected_profile=@ByteArray\((.*)\)', open(os.path.join(GAME, 'ModOrganizer.ini'), encoding='utf-8', errors='replace').read()).group(1)
    items = loadorder.items(loadorder.MO2(GAME, prof, wbatch.find_data()), log=lambda s: None)
    ini = os.path.join(GAME, 'mods', 'FORESKIN - SACK (dev)', 'config', 'FORESKIN', 'Addons', 'SACK', 'items_local.ini')
cat = {r['edid'].lower(): r['cat'] for r in items.values() if r['edid']}
out, n, miss = [], 0, 0
for line in open(ini, encoding='utf-8', errors='replace').read().splitlines():
    m = re.match(r'^([^;=\[][^=]*)=([^,]+),(\d+),(\d+)(?:,\d+)?$', line)
    if m:
        c = cat.get(m.group(1).lower())
        if c is None: miss += 1; c = 0
        line = '%s=%s,%s,%s,%d' % (m.group(1), m.group(2), m.group(3), m.group(4), c); n += 1
    out.append(line)
open(ini, 'w', newline='\r\n').write('\n'.join(out) + '\n')
import collections
print(ini, n, 'lines,', miss, 'not found;', dict(collections.Counter(int(l.rsplit(',', 1)[1]) for l in out if re.match(r'^[^;\[].*=.*,\d+,\d+,\d+$', l))))
