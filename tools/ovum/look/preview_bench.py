"""0.59 previews: what stands in the REPAIR window (Rpr) and the WEAPON MODS window (Mdf) of GEAR.
A model (REPAIR / MODS below, or a .json with the same keys) -> tile values; pictures: (file, width : height)."""
import json

STAND = ('interface\\icons\\standin.dds', 2.0)
BK = 'FORESKIN\\Addons\\OVUM\\bank\\'

REPAIR = {
    # the stock formula with Repair 62 and JIP's limit (62 x 0.6 + 40 = 77 %)
    'name': 'Hunting Shotgun', 'path': 'WEAPONS  /  SHOTGUNS', 'pic': STAND, 'now': .534, 'after': .6975, 'cap': .772,
    'rows': [('st_dmg', 'DAMAGE', '66', '74'), ('st_dps', 'DPS', '58', '65'), ('cur', 'VALUE', '148', '221')],
    'parts': [('Hunting Shotgun', '41%   VALUE 100', '+16%', 1, STAND),
              ('Police Shotgun', '22%   VALUE 60', '+7%', 0, STAND),
              ('Field Shotgun', '64%   VALUE 190', '+7%', 0, STAND),
              ('Weapon Repair Kit', '3 CARRIED', 'KIT', 0, STAND)],
    'hover': 2, 'skill': 'REPAIR SKILL 62', 'used': '1 ITEM WILL BE USED UP', 'go': 'REPAIR',
}
MODS = {
    'name': 'Silenced 10mm Pistol', 'path': 'WEAPONS  /  PISTOLS', 'pic': STAND, 'pick': 1,
    'cards': [('Extended Magazine', 'Holds more rounds.', '+4 ROUNDS', 2, STAND),
              ('Laser Sight', 'Tighter spread.', 'SPREAD -0.2', 1, STAND),
              ('Fast Trigger', 'Fires faster.', 'FIRE RATE +50%', 0, STAND)],
    'stats': [('MAGAZINE', '16', ''), ('SPREAD', '0.5', '0.3'), ('FIRE RATE', '1.0', ''), ('DAMAGE', '30', ''),
              ('WEIGHT', '3.0', ''), ('VALUE', '200', '350')],
    'skill': '1 OF 3 FITTED', 'used': 'A FITTED MOD CANNOT BE TAKEN OFF AGAIN', 'go': 'FIT MOD',
}


# 0.59 DROP...: Bald's 19 Bandages (gear_snapshot.ini 2026-12-30: cell C45 "19", IvW "WEIGHT 436 / 457"), a Bandage
# weighing 1 (the brief's 436 > 417); the window opens at the most, as the stock quantity menu
AMOUNT = {'name': 'Bandage', 'max': 19, 'am': 19, 'wt': 1.0, 'carried': 436.0, 'hover': -1}


def amount(m):
    """the tile values BnAmt.gek writes (its draw part, the same arithmetic)"""
    v = {'Qty/_on': '1', 'Qty/_max': '%g' % m['max'], 'Qty/_am': '%g' % m['am'], 'Qty/_wt': '%g' % m['wt'],
         'Qty/_wn': '1' if m['wt'] > 0 else '0', 'Qty/N/string': 'DROP  ' + (m['name'].upper() if len(m['name']) <= 20 else m['name'].upper()[:18] + '..'), 'Qty/M/string': '/ %d' % m['max'],
         'Qty/Q/string': '%d' % m['am']}
    q = (m['am'] - 1) / (m['max'] - 1) if m['max'] > 1 else 1
    kx = 12 + int(max(q, 0) * 161 + 0.5)
    v['Qty/Kn/x'] = '%g' % kx
    v['Qty/Fl/width'] = '%g' % (kx - 9)
    now, aft = round(m['carried'] * 10) / 10, round((m['carried'] - m['wt'] * m['am']) * 10) / 10
    v['Qty/P/string'] = 'WEIGHT %g > %g' % (now, max(aft, 0))
    for i in range(6):
        v['Qty/B%d/_hov' % i] = '1' if i == m.get('hover', -1) else '0'
    return v


def card_keys(state, path, page):
    """GearCard.gek's rule for Cd/Kr and Cd/Km: Kr _has 1 only for a weapon (type 40) or armour (24) copy whose record
    has health, _en 0 at full condition; Km _has 1 only for a weapon with a mod slot, _en 1 when an unfitted slot's mod
    is carried. The .json's 'card' gives the item (type, health, cond, slots, can_fit) and any other card value."""
    m = json.load(open(path, encoding='utf-8')) if path else {}
    c = m.get('card', {})
    ty, hp = c.get('type', 0), c.get('health', 0)
    kr = 1 if ty in (40, 24) and hp > 0 else 0
    km = 1 if ty == 40 and c.get('slots', 0) > 0 else 0
    v = {'Cd/Kr/_has': str(kr), 'Cd/Km/_has': str(km),
         'Cd/Kr/_en': '0' if c.get('cond', 0) >= 0.995 else '1', 'Cd/Km/_en': '1' if c.get('can_fit') else '0'}
    v.update(c.get('values', {}))
    return v


def values(state, path=None):
    if state == 'amount':
        m = json.load(open(path, encoding='utf-8')) if path else AMOUNT
        pics = {}
        for t, (edid, icon) in m.get('items', {}).items():
            if t == 'Cd':
                pics[t] = pic_of(edid, icon, 16)
        return amount(m), pics
    m = json.load(open(path, encoding='utf-8')) if path else (REPAIR if state == 'repair' else MODS)
    if 'tiles' in m:
        # 0.59: a dump of what OVUM.dll's own code wrote into the window (dt_test BENCH_DUMP); pictures stand in
        v = {k: x for k, x in m['tiles'].items() if not k.endswith('/filename') or '/Ic/' in k}
        r = 'Rpr' if state == 'repair' else 'Mdf'
        pics = {r: STAND}
        for i in range(7 if r == 'Rpr' else 3):
            t = '%s/%s%d' % (r, 'R' if r == 'Rpr' else 'C', i)
            if v.get(t + '/_has') == '1':
                pics[t] = STAND
        # the item behind each picture (tile -> [EditorID, Pip-Boy ICON path]): found the way Pic.gek finds it (the
        # S.P.E.R.M. index first, a made picture keeping its cells' shape; else the Pip-Boy picture as a square, PicPut's
        # inset in from the box: 8 for the window's item, 2 for a row / card)
        for t, (edid, icon) in m.get('items', {}).items():
            if t in pics or t == 'Cd':
                pics[t] = pic_of(edid, icon, 16 if t == 'Cd' else 8 if '/' not in t else 2)
        return v, pics
    v = {}
    r = 'Rpr/' if state == 'repair' else 'Mdf/'
    put = lambda k, x: v.__setitem__(r + k, str(x))
    put('_on', 1)
    put('N/string', ' ')
    put('Nm/string', m['name'])
    put('Pa/string', m['path'])
    pics = {r[:-1]: m['pic']}
    if state == 'repair':
        put('_now', m['now'])
        put('_aft', m['after'])
        put('_cap', m.get('cap', 1))
        put('Cx/string', 'MAX %d%%' % round(m.get('cap', 1) * 100))
        n = sum(p[3] for p in m['parts'])
        put('_n', n if m['parts'] else -1)
        put('Cn/string', '%d%%' % round(m['now'] * 100))
        put('Ca/string', '%d%%' % round(m['after'] * 100) if n else ' ')
        put('Ct/string', '%d THAT FIT' % len(m['parts']) if m['parts'] else ' ')
        for i, (ic, lab, a, b) in enumerate(m['rows']):
            t = 'K%d/' % i
            put(t + '_has', 1)
            put(t + '_up', 1 if b else 0)
            put(t + 'Ic/filename', BK + ic + '.dds')
            put(t + 'L/string', lab)
            put(t + 'V/string', a)
            put(t + 'A/string', b or a)
        for i, (name, sub, gain, sel, pic) in enumerate(m['parts'][:7]):
            t = 'R%d/' % i
            put(t + '_has', 1)
            put(t + '_sel', sel)
            put(t + '_hov', 1 if i == m.get('hover', 2) else 0)
            put(t + 'N/string', name)
            put(t + 'S/string', sub)
            put(t + 'G/string', gain)
            pics[r + t[:-1]] = pic
    else:
        put('_sel', m['pick'] if m['cards'] else -1)
        for i, (name, words, effect, st, pic) in enumerate(m['cards']):
            t = 'C%d/' % i
            put(t + '_has', 1)
            put(t + '_st', st)
            put(t + '_sel', 1 if i == m['pick'] else 0)
            put(t + 'Sl/string', 'MOD %d' % (i + 1))
            put(t + 'N/string', name)
            put(t + 'D/string', words)
            put(t + 'G/string', effect)
            pics[r + t[:-1]] = pic
        for i, (lab, a, b) in enumerate(m['stats']):
            t = 'V%d/' % i
            put(t + '_has', 1)
            put(t + '_up', 1 if b else 0)
            put(t + 'L/string', lab)
            put(t + 'N/string', a)
            put(t + 'A/string', b or ' ')
    put('Sk/string', m['skill'])
    put('Us/string', m['used'])
    put('Go/_act', m.get('act', 1))
    put('Go/L/string', m['go'])
    return v, pics


_SPERM = [None]


def sperm_index():
    """FORESKIN/SPERM/items.ini [Icon] (EditorID -> picture, across, down) of the S.P.E.R.M. mod in Bald's MO2"""
    if _SPERM[0] is None:
        import glob, os
        here = os.path.dirname(os.path.abspath(__file__))
        idx = {}
        game = here
        while game != os.path.dirname(game) and not os.path.isdir(os.path.join(game, 'game', 'mods')):
            game = os.path.dirname(game)
        game = os.path.join(game, 'game')
        for f in sorted(glob.glob(os.path.join(game, 'mods', '*', 'config', 'FORESKIN', 'SPERM', 'items.ini'))):
            sec = None
            for line in open(f, encoding='cp1252', errors='replace'):
                line = line.strip()
                if line.startswith('['):
                    sec = line
                elif sec == '[Icon]' and '=' in line:
                    k, val = line.split('=', 1)
                    idx.setdefault(k.lower(), val.split(','))
        _SPERM[0] = idx
    return _SPERM[0]


def pic_of(edid, icon, inset):
    """Pic.gek + PicPut.gek: (file, made, across, down, inset)"""
    e = sperm_index().get(edid.lower())
    if e and len(e) >= 3:
        return ('FORESKIN\\SPERM\\%s.dds' % e[0], 1, float(e[1]), float(e[2]), inset)
    return (icon, 0, 1.0, 1.0, inset)


def place(ui, setv, pics, G):
    """each picture into its tile's box _ix _iy _iw _ih the way PicPut.gek puts it: a made picture keeps its shape as
    big as fits; a Pip-Boy picture is a square, inset in from the box; a (file, shape) stand-in keeps its shape"""
    for tile, p in pics.items():
        b = [float(ui.trait_el(G + tile + '/' + n)[1].text) for n in ('_ix', '_iy', '_iw', '_ih')]
        fn = p[0]
        if len(p) == 5 and p[1] == 0:
            b = [b[0] + p[4], b[1] + p[4], b[2] - 2 * p[4], b[3] - 2 * p[4]]
            w = h = min(b[2], b[3])
        else:
            shape = p[2] / p[3] if len(p) == 5 else p[1]
            w = min(b[2], b[3] * shape)
            h = w / shape
        for tr, val in (('filename', fn), ('x', '%g' % (b[0] + (b[2] - w) / 2)), ('y', '%g' % (b[1] + (b[3] - h) / 2)),
                        ('width', '%g' % w), ('height', '%g' % h)):
            setv('P/G/%s/I/%s' % (tile, tr), val)
