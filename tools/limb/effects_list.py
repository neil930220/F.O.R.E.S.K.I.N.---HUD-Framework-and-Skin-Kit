"""Read-only: the full list of the effects the status ring can show in a load order, as markdown, from the JSON of
effects_scan.py and core/config/FORESKIN/Effects.ini.
    python3 effects_scan.py "<MO2 profile>" fx.json
    python3 effects_list.py fx.json docs/LIMB_EFFECTS_FULL.md
Rows: every ALCH with a timed effect (chems, medicine, food, drink), every SPEL that is an addiction, poison or
disease or a spell with a timed effect, and the abilities Effects.ini lists. The icon column is what DxEffects.gek
shows today: the Effects.ini picture, else (timed only) chem / medic / food / alcohol by the item type, else buff /
debuff by the effect's Hostile / Detrimental flag; an untimed source Effects.ini does not list is hidden."""
import os, re, sys, json, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
ETYP = {10: 'chem', 11: 'medic', 12: 'food', 13: 'alcohol'}
SPIT = {0: 'spell', 1: 'disease', 4: 'ability', 5: 'poison', 10: 'addiction'}
KIND = {'0': '', '1': 'harmful', '2': 'withdrawal'}


def main():
    db = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    icons = {}
    for line in open(os.path.join(ROOT, 'core', 'config', 'FORESKIN', 'Effects.ini'), encoding='utf-8'):
        m = re.match(r'\s*([^;\[\s][^=]*?)\s*=\s*([^,\s]+)(?:,(\d))?', line)
        if m:
            icons[m.group(1).lower()] = (m.group(2), m.group(3) or '0')

    def bad(rec):
        for e in rec['effects']:
            mg = db.get(e['mgef'])
            if mg and mg.get('mflags', 0) % 2 == 1 or mg and (mg.get('mflags', 0) // 4) % 2 == 1:
                return True
        return False

    def mapping(rec, timed):
        hit = icons.get(rec.get('edid', '').lower())
        if hit:
            ico, kind = hit
            if ico == '-':
                return 'hidden (Effects.ini)', ''
            return ico, KIND.get(kind, kind)
        if not timed:
            return 'hidden (not listed)', ''
        if rec['type'] == 'ALCH' and rec.get('etyp') in ETYP:
            return ETYP[rec['etyp']] + ' (fallback)', ''
        return ('debuff (fallback)', 'harmful') if bad(rec) else ('buff (fallback)', '')

    rows = collections.defaultdict(list)
    for key, r in db.items():
        if r['type'] not in ('ALCH', 'SPEL'):
            continue
        dur = max([e.get('dur', 0) for e in r['effects']] or [0])
        timed = dur > 0
        if r['type'] == 'ALCH':
            if not timed:
                continue
            group = 'Items (chems, medicine, food, drink) with a timed effect'
            typ = ETYP.get(r.get('etyp'), 'other (%s)' % r.get('etyp'))
        else:
            sp = r.get('spit')
            typ = SPIT.get(sp, str(sp))
            listed = r.get('edid', '').lower() in icons
            if sp in (1, 5, 10):
                group = 'Addictions, poisons, diseases'
            elif sp == 0 and timed:
                group = 'Spells with a timed effect'
            elif listed:
                group = 'Abilities and untimed spells listed in Effects.ini (hardcore stages, Well Rested, withdrawal ...)'
            else:
                continue
        ico, kind = mapping(r, timed)
        rows[group].append((r.get('edid', '?'), r.get('name', '') or '', r['plugin'], typ,
                            fmt(dur) if timed else '-', ico, kind))

    order = ['Items (chems, medicine, food, drink) with a timed effect', 'Spells with a timed effect',
             'Addictions, poisons, diseases',
             'Abilities and untimed spells listed in Effects.ini (hardcore stages, Well Rested, withdrawal ...)']
    total = sum(len(v) for v in rows.values())
    pics = collections.Counter(r[5] for v in rows.values() for r in v)
    L = ['# B.O.N.E.R. - every effect the status ring can show in this load order',
         '',
         'Made by `tools/limb/effects_list.py` from the active MO2 profile ("M - Vegas Shaders Test", 249 plugins) and',
         '`core/config/FORESKIN/Effects.ini`, %d rows. **Icon** = the picture the ring shows today (a file in' % total,
         '`textures/FORESKIN/Effects/`). "(fallback)" means Effects.ini does not list it, so it gets a generic picture.',
         '"hidden" means it never shows. **Kind** = harmful / withdrawal is red in the ring. **Duration** is the longest',
         'effect of the item, in game seconds (m:ss / h).',
         '',
         '## Pictures in use (what to draw)',
         '',
         '| icon | rows |', '|---|---|']
    for p, n in sorted(pics.items(), key=lambda x: (-x[1], x[0])):
        L.append('| %s | %d |' % (p, n))
    for g in order:
        v = sorted(rows.get(g, []), key=lambda r: (r[5], r[2].lower(), r[0].lower()))
        L += ['', '## %s (%d)' % (g, len(v)), '', '| EditorID | in-game name | plugin | type | duration | icon | kind |',
              '|---|---|---|---|---|---|---|']
        for r in v:
            L.append('| ' + ' | '.join(x.replace('|', '/') for x in r) + ' |')
    open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print(out, total, 'rows')


def fmt(s):
    if s >= 3600:
        return '%gh' % round(s / 3600, 1)
    return '%d:%02d' % (s // 60, s % 60)


if __name__ == '__main__':
    main()
