"""Writes the [Short] section (shortname.py, shortnames.ini) into an existing index - nothing measured again.
  python3 tools/item_icons/addshort.py stock            sack/config/.../items.ini (FNV + DLC)
  python3 tools/item_icons/addshort.py local [profile]  the dev mod's items_local.ini (the MO2 profile)"""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import count, loadorder, shortname, batch as wbatch
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'game'))
CFG = os.path.join(HERE, '..', '..', 'sack', 'config', 'FORESKIN', 'Addons', 'SACK')
if sys.argv[1] == 'stock':
    items = count.items(wbatch.find_data(), wbatch.PLUGINS)
    ini = os.path.join(CFG, 'items.ini')
else:
    prof = sys.argv[2] if len(sys.argv) > 2 else re.search(r'selected_profile=@ByteArray\((.*)\)', open(os.path.join(GAME, 'ModOrganizer.ini'), encoding='utf-8', errors='replace').read()).group(1)
    items = loadorder.items(loadorder.MO2(GAME, prof, wbatch.find_data()), log=lambda s: None)
    ini = os.path.join(GAME, 'mods', 'FORESKIN - SACK (dev)', 'config', 'FORESKIN', 'Addons', 'SACK', 'items_local.ini')
by = {r['edid'].lower(): r for r in items.values() if r['edid']}
ov = shortname.overrides(os.path.join(CFG, 'shortnames.ini'))
lines = open(ini, encoding='cp1252', errors='replace').read().splitlines()
if '[Short]' in lines: lines = lines[:lines.index('[Short]')]
while lines and not lines[-1].strip(): lines.pop()
short, n = [], 0
for l in lines:
    m = re.match(r'^([^;=\[][^=]*)=[^,]+,(\d+),\d+', l)
    if m and m.group(1).lower() in by:
        t = shortname.for_item(by[m.group(1).lower()], int(m.group(2)), ov)
        short.append('%s=%s' % (m.group(1), t or '-')); n += 1
lines += ['', '[Short]'] + short
open(ini, 'w', encoding='cp1252', newline='\r\n').write('\n'.join(lines) + '\n')
print(ini, n, 'short names,', sum(1 for s in short if s.endswith('=-')), 'empty')
