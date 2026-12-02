# Drop [TgtOwned]'s per-type moves (MoveX.<Type> / MoveY.<Type>) for prompt types the game never marks as stealing.
# OWNED shows only with TgtSteal (action "Steal" or the key line painted red), so on these types the lines were dead;
# they came from skin_prompt_types.py copying every Tgt widget's moves to all types (commit 82d3946).
# [TgtOwned] also gets "& !TgtPickpocket" (no OWNED while pickpocketing - user screenshot 2026-12-02); a section whose
# ShowWhen has !TgtPickpocket can never show on a person / merchant either, so those moves go too.
# Re-runnable; only touches lines inside sections whose ShowWhen names TgtSteal.
#   python3 tools/skin_owned_types.py <fallout_nuclear_sunset dir> [--dev] [--dry]
import sys, re, os, shutil, time
D = sys.argv[1]
DEV = '--dev' in sys.argv
DRY = '--dry' in sys.argv
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# keep in step with the editor's kPrmCanSteal (editor/src/main.cpp)
NO_STEAL = ['Creature', 'Water', 'Furniture', 'Workbench', 'Reloading', 'Chemistry', 'Cooking', 'Activator',
            'Radio', 'Casino']
files = [W + '/eft/config/FORESKIN/Skins/EFT/skin.ini', W + '/core/config/FORESKIN/Skins/Vanilla/skin.ini']
if DEV:
    files += [D + '/game/mods/FORESKIN - EFT (dev)/config/FORESKIN/Skins/EFT/skin.ini',
              D + '/game/mods/FORESKIN (dev)/config/FORESKIN/Skins/Vanilla/skin.ini']
PICKPOCKET = ['Person', 'Merchant']
pat = re.compile(r'^\s*Move[XY]\.(' + '|'.join(NO_STEAL) + r')\s*=', re.I)
patpk = re.compile(r'^\s*Move[XY]\.(' + '|'.join(NO_STEAL + PICKPOCKET) + r')\s*=', re.I)
for f in files:
    raw = open(f, 'rb').read().decode('utf-8')
    crlf = '\r\n' in raw
    lines = raw.replace('\r\n', '\n').split('\n')
    # sections: [start, end) by header lines
    heads = [i for i, l in enumerate(lines) if l.startswith('[')] + [len(lines)]
    drop = set()
    changed = False
    for a, b in zip(heads, heads[1:]):
        swi = [i for i in range(a + 1, b) if re.match(r'^\s*ShowWhen\s*=', lines[i], re.I)]
        if not swi or 'tgtsteal' not in lines[swi[0]].lower():
            continue
        if lines[a].strip().lower() == '[tgtowned]' and 'tgtpickpocket' not in lines[swi[0]].lower():
            lines[swi[0]] = lines[swi[0]].rstrip() + ' & !TgtPickpocket'
            changed = True
            print('  ShowWhen ->', lines[swi[0]])
        nopk = re.sub(r'\s+', '', lines[swi[0]].lower()).find('!tgtpickpocket') >= 0
        for i in range(a + 1, b):
            if (patpk if nopk else pat).match(lines[i]):
                drop.add(i)
        print('%s %s: %d lines' % (os.path.basename(os.path.dirname(f)), lines[a].strip(), len([i for i in drop if a < i < b])))
    if not (drop or changed) or DRY:
        continue
    if DEV and '/game/mods/' in f:
        bk = D + '/HSF_dev_attic/incoming/owned-' + time.strftime('%Y%m%d-%H%M%S') + '-' + os.path.basename(os.path.dirname(f)) + '.skin.ini'
        shutil.copyfile(f, bk)
        print('  backup', bk)
    out = '\n'.join(l for i, l in enumerate(lines) if i not in drop)
    if crlf:
        out = out.replace('\n', '\r\n')
    open(f, 'wb').write(out.encode('utf-8'))
