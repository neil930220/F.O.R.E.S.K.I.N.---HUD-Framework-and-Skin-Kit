"""S.A.C.K. short names (EFT's ShortName - FNV has none): a name for the top right of an item's tile that fits inside
its own cells. Written into the index as [Short] EditorID=<text>; Fill.gek shows it. shortnames.ini [Short]
(EditorID=text) wins - curated names, the player can change them.
Fit: the text is drawn with zoom 38 in a tile <cells> x 56 units wide (Build scales the zoom with the cell size, so
the fit holds for any cell size), 5 units free at each side; WIDTH is each
cp1252 byte's advance in FORESKIN_Bender.fnt (the same as the game font 3 in a VUI+ setup). Too long after the rules:
words get shortened, then dropped from the end, then cut with "..." (one character, cp1252 0x85). A 1-cell item
gets nothing rather than a cut stub."""
import re

WIDTH = [0.0] * 32 + [7.65, 6.38, 7.02, 18.72, 13.88, 17.88, 15.43, 3.31, 6.38, 6.38, 9.62, 11.98, 3.83, 11.48, 3.83, 12.91,
    15.4, 9.18, 13.92, 13.64, 14.18, 14.26, 14.91, 12.88, 15.38, 14.91, 3.83, 3.98, 8.9, 11.48, 8.9, 13.88, 22.41, 14.74, 15.68,
    14.77, 15.96, 13.59, 13.34, 15.43, 16.45, 9.1, 13.44, 14.36, 13.08, 21.22, 16.48, 16.2, 15.43, 16.2, 15.43, 13.88, 12.88,
    15.94, 14.95, 23.16, 13.88, 14.28, 13.13, 5.71, 12.91, 5.71, 11.98, 11.38, 5.1, 14.05, 14.3, 13.11, 14.28, 13.36, 9.51,
    13.21, 14.28, 5.51, 5.45, 12.57, 5.2, 21.19, 14.3, 13.95, 14.28, 14.05, 11.7, 12.16, 10.91, 14.3, 12.75, 18.56, 11.52,
    12.57, 11.52, 8.13, 5.77, 8.13, 15.91, 7.65, 14.77, 7.65, 3.57, 7.65, 7.02, 11.48, 10.45, 10.45, 7.65, 26.55, 13.88, 8.9,
    23.28, 7.65, 13.13, 7.65, 7.65, 3.57, 3.57, 7.02, 7.02, 9.95, 13.41, 18.16, 7.65, 18.59, 12.16, 8.9, 21.57, 7.65, 11.52,
    14.28, 7.65, 7.65, 13.11, 7.65, 14.77, 14.28, 5.77, 13.08, 7.65, 21.91, 7.65, 15.23, 10.45, 0.0, 21.91, 7.65, 8.92, 11.98,
    7.65, 7.65, 7.65, 14.3, 13.29, 7.65, 7.65, 7.65, 7.65, 15.23, 7.65, 7.65, 7.65, 7.65, 14.74, 14.74, 14.74, 14.74, 14.74,
    14.74, 21.88, 14.77, 13.59, 13.59, 13.59, 13.59, 9.1, 9.1, 9.1, 9.1, 7.65, 16.48, 16.2, 16.2, 16.2, 16.2, 16.2, 9.92, 16.2,
    15.94, 15.94, 15.94, 15.94, 14.28, 7.65, 15.43, 14.05, 14.05, 14.05, 14.05, 14.05, 14.05, 21.22, 13.11, 13.36, 13.36,
    13.36, 13.36, 5.51, 5.51, 5.51, 5.51, 7.65, 14.3, 13.95, 13.95, 13.95, 13.95, 13.95, 11.98, 13.95, 14.3, 14.3, 14.3, 14.3,
    12.57, 7.65, 12.57]
ZOOM, CELL, MARGIN = 0.38, 56.0, 10.0
ELL = '…'                                    # cp1252 0x85

def width(t):
    return sum(WIDTH[b] for b in t.encode('cp1252', 'replace'))

def budget(cells):
    return (CELL * cells - MARGIN) / ZOOM

# whole words / phrases, case-insensitive, longest first
WORDS = [('Sunset Sarsaparilla', 'Sarsap.'), ('Submachine Gun', 'SMG'), ('Sub-Machine Gun', 'SMG'),
    ('Electron Charge Pack', 'ECP'), ('Microfusion Cell', 'MFC'), ('Energy Cell', 'ECell'), ('Flamer Fuel', 'Fuel'),
    ('Mini Nuke', 'Nuke'), ('Hollow Point', 'HP'), ('Armor Piercing', 'AP'), ('Jacketed Soft Point', 'JSP'),
    ('Jacketed Hollow Point', 'JHP'), ('Hand Load', 'HL'), ('Max Charge', 'MC'), ('Over Charge', 'OC'),
    ("Dragon's Breath", 'DB'), ('Coin Shot', 'Coin'), ('Power Armor', 'PA'), ('Pre-War', 'PW'),
    ('Big Book of Science', 'Big Book'), ('Weapon Repair Kit', 'Repair Kit'), ('Doctor\'s Bag', 'Doc Bag'),
    ('Reinforced', 'Rf.'), ('Irradiated', 'Irr.'), ('Purified', 'Pur.'), ('Condensed', 'Cond.'), ('Assault', 'Aslt.'),
    ('Carbine', 'Crb.'), ('Launcher', 'Lnchr'), ('Repeater', 'Rptr'), ('Revolver', 'Rev.'), ('Grenade', 'Gren.'),
    ('Holotape', 'Holo'), ('Schematics', 'Sch.'), ('Brotherhood', 'BoS'), ('Explosive', 'Exp.'), ('Incendiary', 'Inc.'),
    ('Surplus', 'Surp.'), ('Magnum', 'Mag.'), ('Optimized', 'Opt.'), ('Lightweight', 'Light'), ('Extended', 'Ext.'),
    ('Magazine', 'Mag.'), ('Mutated', 'Mut.'), ('Radscorpion', 'Radsc.'), ('Uniform', 'Unif.'), ('Platinum', 'Plat.'),
    ('Leather', 'Leath.'), ('Helmet', 'Helm'), ('Armor', 'Armor'), ('Jumpsuit', 'Jmpst'), ('Outfit', 'Outfit')]
DROP = {'round', 'rounds', 'shell', 'shells', 'cartridge', 'shotgun shell', 'of', 'the', 'a'}

def _apply_words(t):
    for a, b in sorted(WORDS, key=lambda x: -len(x[0])):
        t = re.sub(r'(?<![\w.])' + re.escape(a) + r'(?![\w])', b, t, flags=re.I)
    return t

def _ammo(name):
    # ".308 Round, JSP" -> ".308 JSP"; "12 Gauge Shotgun Shell, Magnum" -> "12ga Mag."; "10mm Round" -> "10mm"
    base, _, var = name.partition(',')
    base = re.sub(r'\b(\d+)\s*(gauge|ga\.?)', r'\1ga', base, flags=re.I)
    words = [w for w in base.split() if w.lower().strip('.') not in DROP and w.lower() not in ('shotgun',)]
    out = ' '.join(words)
    if var.strip():
        out += ' ' + var.strip()
    return out

LOAD_DROP = re.compile(r'^(\d+\s*gr\.?|\d+\s*grain)$', re.I)
LOAD_TOKENS = {'FMJ', 'JHP', 'JSP', 'JHC', 'JFP', 'JFN', 'HP', 'SP', 'AP', 'SWC', 'API', 'HEAB', 'MATCH', 'TRACER', 'SLUG'}
LOAD_WORDS = {'hand load': 'HL', 'handload': 'HL', 'hollow point': 'HP', 'armor piercing': 'AP', 'armour piercing': 'AP', 'soft point': 'SP',
              'jacketed soft point': 'JSP', 'jacketed hollow point': 'JHP', 'buckshot': 'Buck', 'birdshot': 'Bird',
              'explosive': 'Exp.', 'incendiary': 'Inc.', 'surplus': 'Surplus', 'plinking': 'Plink', 'max charge': 'MC',
              'over charge': 'OC', 'optimized': 'Opt.', 'bean bag': 'Bean', 'coin shot': 'Coin', "dragon's breath": 'DB'}

def _load_parts(name):
    """(calibre, [load parts]) of an ammo name: '10mm (JHP)' -> ('10mm', ['JHP']); '5.56 NATO (SS109, AP)' ->
    ('5.56 NATO', ['SS109', 'AP']); '12 Gauge, Bean Bag' -> ('12 Gauge', ['Bean Bag']); no load -> (name, [])"""
    name = re.sub(r'\s*\bammo\s*box\b.*$|\s*\[\d+\]\s*$', '', name, flags=re.I).strip()    # a box: as its rounds
    m = re.match(r'^(.*?)\s*\((.*)\)\s*$', name)
    if m: base, var = m.group(1), m.group(2)
    elif ',' in name: base, var = name.split(',', 1)
    else:                                            # '.380 ACP JHP', '10mm Auto AP': a load word at the end
        w = name.split()
        if len(w) > 1 and w[-1].upper().strip('+') in LOAD_TOKENS: base, var = ' '.join(w[:-1]), w[-1]
        else: return name, []
    parts = [x.strip() for x in re.split(r',|(?<!\d)/(?!\d)', var) if x.strip()]
    parts = [re.sub(r'\s*\(.*?\)|\s+obsolete\b', '', x, flags=re.I).strip() for x in parts]
    parts = [LOAD_WORDS.get(x.lower(), x) for x in parts if x and not LOAD_DROP.match(x)]
    return base.strip(), [x for x in parts if x.lower() not in ('fmj',)] or ([] if any(x.lower() == 'fmj' for x in parts) else [])

def _ammo_load(name, b):
    """the short name of an ammo with a load in its name: calibre + load when it fits, else the load alone (all parts,
    then the last, then the first); '' = no load (the calibre rules go on)"""
    base, parts = _load_parts(name.strip())
    if not parts: return ''
    cal = _apply_words(_ammo(base)).strip()
    for t in (cal + ' ' + ' '.join(parts), ' '.join(parts), parts[-1], parts[0]):
        t = re.sub(r'\s+', ' ', t).strip()
        if t and width(t) <= b: return t
        t2 = _apply_words(t)
        if t2 and width(t2) <= b: return t2
    return ''

def make(name, kind, cells, override=None):
    """kind: record type ('AMMO', 'WEAP', ...). Returns '' when nothing fits a 1-cell item."""
    b = budget(cells)
    t = re.sub(r'[\x00-\x1f]', '', override or name or '').strip()   # sorting marks some mods put in front (\x07)
    if override:
        return t if width(t) <= b else _cut(t, b, cells)
    if kind == 'AMMO':                               # the load first when calibre + load do not fit (as EFT: "JHP")
        v = _ammo_load(t, b)
        if v: return v
    t = re.sub(r'\s*\(.*?\)', '', t).strip()
    if t.lower().startswith('the '): t = t[4:]
    if kind == 'AMMO': t = _ammo(t)
    t = re.sub(r'\s*,\s*', ' ', t)
    if width(t) <= b: return t
    t = _apply_words(t)
    t = re.sub(r'\s+', ' ', t).strip()
    if width(t) <= b: return t
    words = t.split(' ')
    fits = lambda ws: width(' '.join(ws)) <= b
    # 1. shorten long words to 4 letters + "." from the last one on - the first word stays whole
    for i in range(len(words) - 1, 0, -1):
        w = words[i]
        if len(w) > 5 and not w.endswith('.') and not re.match(r'^[\d.]+', w):
            words[i] = w[:4] + '.'
            if fits(words): return _tidy(words)
    # 2. drop words from the end (and a connector left at the end: "Rum & Nuka" -> "Rum")
    while len(words) > 1 and not fits(_tidy_list(words)):
        words.pop()
    words = _tidy_list(words)
    # only an abbreviated adjective left ("Pur."): the noun at the end reads better ("Water"), when it fits
    if len(words) == 1 and words[0].endswith('.') and len(t.split(' ')) > 1:
        noun = t.split(' ')[-1]
        if not noun.endswith('.') and noun.lower() not in CONNECT and width(noun) <= b: return noun
    if fits(words): return ' '.join(words)
    # 3. the first word shortened too, then cut
    w = words[0]
    if len(w) > 5 and not re.match(r'^[\d.]+', w):
        words[0] = w[:4] + '.'
        if fits(words): return ' '.join(words)
    t = ' '.join(words)
    return t if width(t) <= b else _cut(t, b, cells)

CONNECT = {'&', 'and', 'of', 'the', '-', '+', 'with', 'a'}

def _tidy_list(words):
    w = list(words)
    while len(w) > 1 and w[-1].lower() in CONNECT: w.pop()
    return w

def _tidy(words):
    return ' '.join(_tidy_list(words))

def _cut(t, b, cells):
    while t and width(t + ELL) > b:
        t = t[:-1].rstrip()
    if cells == 1 and len(t) < 3: return ''
    return t + ELL if t else ''

def overrides(path):
    """shortnames.ini: [Short] EditorID=text and [ShortByName] Item Name=text -> ({edid: text}, {name: text}),
    keys in lower case"""
    by_id, by_name = {}, {}
    try:
        sec = ''
        for line in open(path, encoding='cp1252', errors='replace'):
            line = line.strip()
            if line.startswith('['): sec = line.lower(); continue
            if '=' in line and not line.startswith(';'):
                k, v = line.split('=', 1)
                if sec == '[short]': by_id[k.strip().lower()] = v.strip()
                elif sec == '[shortbyname]': by_name[k.strip().lower()] = v.strip()
    except OSError: pass
    return by_id, by_name

def for_item(r, cells, ov):
    """r: an item record dict (edid, name, type); ov: overrides(...)"""
    o = ov[0].get(r['edid'].lower()) or ov[1].get(r['name'].lower())
    return make(r['name'], r['type'], cells, o)
