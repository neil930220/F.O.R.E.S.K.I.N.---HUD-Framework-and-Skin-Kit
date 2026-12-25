"""S.A.C.K. ammo pictures: one cartridge of the calibre, made here as a mesh (the game has no model of a single round -
only boxes, piles of empty cases and ejected empty cases). The display profile controls visual weight inside a 1 x 1
cell, independently of the model dimensions and the load.
  calibre(r)            -> (calibre, variant) for an AMMO record (EditorID, then name), or None: keep its own model
  shapes(cal, var)      -> shapes for batch.rasterise_fast / shade_sperm (each with a flat 'color', no texture)
  view(pose)            -> (h, u) the camera; POSE is the one S.P.E.R.M. uses
  python3 tools/item_icons/cartridge.py   -> _work/cartridges.png (every calibre in every pose)"""
import math, re, zlib
import numpy as np

VERSION = 'k12'          # bump when the cartridge pictures change (S.P.E.R.M. draws them again)

# ---------------------------------------------------------------- colours (linear-ish 0..1, before shading)
BRASS = (0.80, 0.60, 0.28)
BRASS_DULL = (0.55, 0.43, 0.24)          # junk rounds: tarnished
NICKEL = (0.72, 0.72, 0.70)
STEEL = (0.30, 0.35, 0.22)               # surplus: green-lacquered steel case
COPPER = (0.78, 0.42, 0.24)
LEAD = (0.46, 0.46, 0.49)
BLACK = (0.08, 0.08, 0.08)
HOLLOW = (0.14, 0.09, 0.06)
TIP_RED = (0.85, 0.10, 0.08)
TIP_BLUE = (0.20, 0.50, 0.95)
TIP_GREEN = (0.15, 0.85, 0.25)           # tracer
OLIVE = (0.30, 0.33, 0.20)
ALU = (0.70, 0.71, 0.72)
YELLOW = (0.85, 0.70, 0.15)
HULL = {'red': (0.70, 0.13, 0.10), 'green': (0.18, 0.45, 0.20), 'yellow': (0.86, 0.70, 0.16), 'blue': (0.18, 0.35, 0.70),
        'orange': (0.90, 0.42, 0.10), 'black': (0.12, 0.12, 0.12), 'purple': (0.42, 0.20, 0.55),
        'bronze': (0.62, 0.40, 0.18), 'crimson': (0.48, 0.035, 0.14)}

# ---------------------------------------------------------------- calibres (mm)
# kind: 'pistol' straight case, 'rifle' bottleneck, 'shell' shotgun, 'grenade'
# L case length, D body diameter (base), M mouth / neck diameter, B bullet diameter, OAL, rim: 'groove' / 'rim' (+R rim
# diameter), S shoulder diameter (rifle), nose: 'round' / 'flat' / 'spitzer' / 'wadcutter', jacket COPPER / LEAD
CAL = {
    '22lr':  dict(kind='pistol', L=15.6, D=5.7, M=5.7, B=5.7, OAL=25.4, rim='rim', R=6.9, nose='round', jacket=LEAD),
    '9mm':   dict(kind='pistol', L=19.2, D=9.9, M=9.6, B=9.0, OAL=29.7, rim='groove', nose='round', jacket=COPPER),
    '10mm':  dict(kind='pistol', L=25.2, D=10.8, M=10.7, B=10.2, OAL=32.0, rim='groove', nose='flat', jacket=COPPER),
    '45auto': dict(kind='pistol', L=22.8, D=12.0, M=12.0, B=11.5, OAL=32.4, rim='groove', nose='round', jacket=COPPER),
    '127mm': dict(kind='pistol', L=32.6, D=13.9, M=13.5, B=12.7, OAL=40.0, rim='groove', nose='flat', jacket=COPPER),
    '38spl': dict(kind='pistol', L=29.3, D=9.6, M=9.6, B=9.1, OAL=39.4, rim='rim', R=11.2, nose='round', jacket=LEAD),
    '357':   dict(kind='pistol', L=33.0, D=9.6, M=9.6, B=9.1, OAL=40.0, rim='rim', R=11.2, nose='flat', jacket=COPPER),
    '44spl': dict(kind='pistol', L=29.5, D=11.6, M=11.6, B=10.9, OAL=37.0, rim='rim', R=13.1, nose='round', jacket=LEAD),
    '44mag': dict(kind='pistol', L=32.6, D=11.6, M=11.6, B=10.9, OAL=40.9, rim='rim', R=13.1, nose='flat', jacket=COPPER),
    '4570':  dict(kind='pistol', L=53.5, D=12.7, M=12.2, B=11.6, OAL=64.8, rim='rim', R=15.2, nose='flat', jacket=LEAD),
    '5mm':   dict(kind='rifle', L=28.0, D=7.9, S=7.7, M=5.7, B=5.7, OAL=40.0, rim='groove', nose='spitzer', jacket=COPPER),
    '556':   dict(kind='rifle', L=44.7, D=9.6, S=9.0, M=6.4, B=5.7, OAL=57.4, rim='groove', nose='spitzer', jacket=COPPER),
    '308':   dict(kind='rifle', L=51.2, D=11.9, S=11.5, M=8.7, B=7.8, OAL=71.1, rim='groove', nose='spitzer', jacket=COPPER),
    '50mg':  dict(kind='rifle', L=99.0, D=20.4, S=18.0, M=14.2, B=13.0, OAL=138.0, rim='groove', nose='spitzer', jacket=COPPER),
    '12ga':  dict(kind='shell', L=70.0, D=18.5, R=20.5, head=12.0, hull='red'),
    '20ga':  dict(kind='shell', L=70.0, D=15.6, R=17.5, head=11.0, hull='yellow'),
    '25mm':  dict(kind='grenade', D=25.0, case=18.0, OAL=46.0, body=OLIVE, band=YELLOW, cas=ALU),
    '40mm':  dict(kind='grenade', D=40.0, case=46.0, OAL=99.0, body=OLIVE, band=YELLOW, cas=ALU),
}
CAL.update({
    '22250': dict(kind='rifle', L=48.6, D=12.0, S=10.3, M=6.4, B=5.7, OAL=61.0, rim='groove', nose='spitzer', jacket=COPPER),
    '45lc':  dict(kind='pistol', L=32.6, D=12.2, M=12.1, B=11.5, OAL=41.0, rim='rim', R=13.0, nose='flat', jacket=LEAD),
})

# ---------------------------------------------------------------- which calibre an AMMO record is
# 1. not a single round: boxes, packs, caseless -> keep the item's own model
NOT_ROUND = r'\bbox\b|ammobox|\[\d+\]|\bpack\b|caseless|\bcase\b'
# 2. a metric designation "<bullet> x <case> mm" (9x19mm, 5.45x39, 7.62x54R): one of ours when it is close, else made
#    from the two numbers
METRIC = r'(?<![\d.])(\d{1,2}(?:\.\d{1,2})?)\s*x\s*(\d{2,3})\s*(r\b|mm r\b)?'
KNOWN_METRIC = {(9.0, 19): '9mm', (5.56, 45): '556', (7.62, 51): '308', (12.7, 99): '50mg', (10.0, 25): '10mm'}
# 3. names of our calibres (EditorID or name, lower case) - the more specific first
RULES = [
    (r'shotgun\s*shell', '12ga'),
    (r'50\s*mg|\.50\s*(mg|cal|bmg)|50\s*bmg|50cal', '50mg'),
    (r'12\.?7\s*mm|127mm', '127mm'),
    (r'45[\s-]*70|4570', '4570'),
    (r'45\s*(lc|colt|long\s*colt)', '45lc'),
    (r'45\s*(auto|acp|super)|\.45(?![\d-])', '45auto'),
    (r'44\s*spec', '44spl'),
    (r'44\s*mag|\.44(?![\d-])', '44mag'),
    (r'38\s*spec|\.38(?![\d-])', '38spl'),
    (r'(?<![\d.])\.?357(?!\d)', '357'),
    (r'22\s*-\s*250|22250', '22250'),
    (r'(?<![\d.x])25\s*mm', '25mm'),
    (r'(?<![\d.x])40\s*mm', '40mm'),
    (r'(?<![\d])308|7\.62(?!\s*x)|(?<![\d])762(?!x)', '308'),
    (r'5\.56|(?<![\d])556|\.223|ammo223', '556'),
    (r'22\s*lr|\.22(?![\d-])', '22lr'),
    (r'(?<![\d.x])10\s*mm', '10mm'),
    (r'(?<![\d.x])9\s*mm', '9mm'),
    (r'(?<![\d.x])5\s*mm', '5mm'),
    (r'(?<![\d.])12\s*-?\s*ga(uge)?|12ga', '12ga'),
    (r'(?<![\d.])20\s*-?\s*ga(uge)?|20ga', '20ga'),
]
# 4. any other inch calibre ".338 Lapua", ".40 S&W", ".50-70": made from the diameter and a word for its kind
INCH = r'(?<![\d])\.(\d{2,3})(?:\s*-\s*(\d{2,3}))?'
RIFLE_WORDS = [('win mag', 67.0), ('lapua', 69.0), ('chey', 77.0), ('barrett', 82.0), ('h&h', 72.0), ('hh', 72.0),
               ('grend', 44.7), ('spc', 42.6), ('weatherby', 72.0), ('british', 56.4), ('swiss', 55.6), ('mauser', 57.0),
               ('win', 51.0), ('rem', 51.0), ('norma', 64.0), ('blackout', 34.7), ('blk', 34.7)]
STRAIGHT_LONG = [('carbine', 32.8), ('socom', 40.0), ('marlin', 57.0), ('s&w', 41.0)]   # (s&w: only the big ones)
RIMMED_WORDS = ('colt', 'webley', 'casull', 'magnum', 'special', 'marlin', 'sharps', 'gov')
# variants: (pattern, variant) on the EditorID + name
VARIANTS = [
    (r'armou?r\s*piercing|armorpiercing|\bap\+?\b|\bap\)|ammo\w*ap$', 'ap'),
    (r'hollow\s*point|hollowpoint|jhp|jhc|\bhp\b|ammo\w*hp$', 'hp'),
    (r'jsp|jfp|jfn|swc|soft\s*point|hcfn|lead', 'sp'),
    (r'junk', 'junk'),
    (r'surplus|bulk', 'surplus'),
    (r'tracer', 'tracer'),
    (r'incendiary|\binc\b', 'incendiary'),
    (r'explosive', 'explosive'),
    (r'dragon', 'dragon'),
    (r'flechette', 'flechette'),
    (r'pulse', 'pulse'),
    (r'plasma', 'plasma'),
    (r'slug', 'slug'),
    (r'coin', 'coin'),
    (r'bean', 'bean'),
]
SHELL_VARIANTS = [(r'magnum|40buck|30buck', 'magnum')]

def _clean(t):
    return re.sub(r'[\x00-\x1f]', '', t or '').lower().strip()

def _metric(a, b, rimmed):
    for (ka, kb), c in KNOWN_METRIC.items():
        if abs(ka - a) < 0.15 and abs(kb - b) <= 1: return c
    return 'g_%g_%g_%s_%s' % (a, b, 'rifle' if b / a >= 3.6 else 'pistol', 'rim' if rimmed else 'groove')

def _inch(t):
    """an inch calibre (.338 Lapua, .40 S&W, .30-06, .40-70) or a bare "<d>mm" one (6.8mm SPC, 14mm) - made from the
    bullet's diameter and a word for its kind; None when there is no number"""
    m = re.search(INCH, t)
    if m:
        d = int(m.group(1)) / (100.0 if len(m.group(1)) == 2 else 1000.0) * 25.4    # .40 -> 10.2 mm, .338 -> 8.6 mm
    else:
        m = re.search(r'(?<![\d.x])(?:(\d{1,2}\.\d)\s*(?:mm)?\b|(\d{1,2})\s*mm\b)', t)
        if not m: return None
        d = float(m.group(1) or m.group(2))
    if not 4.0 <= d <= 14.5: return None
    dash = m.group(2) if m.re.pattern == INCH else None
    if dash:
        if d < 8.5:                                   # .30-06, .30-30, .25-35: a rifle case
            return 'g_%.2f_%g_rifle_%s' % (d, {'06': 63.3, '30': 51.8}.get(dash, 50.0), 'rim' if dash == '30' else 'groove')
        return 'g_%.2f_%g_pistol_rim' % (d, round(d * 4.4, 1))       # .40-70, .50-70: black powder, straight, rimmed
    for w, L in RIFLE_WORDS:
        if re.search(r'\b' + re.escape(w), t): return 'g_%.2f_%g_rifle_groove' % (d, L)
    for w, L in STRAIGHT_LONG:
        if w in t and (w != 's&w' or d > 11): return 'g_%.2f_%g_pistol_%s' % (d, L, 'rim' if w in ('marlin', 's&w') else 'groove')
    rim = 'rim' if any(w in t for w in RIMMED_WORDS) else 'groove'
    L = round(d * (3.2 if 'magnum' in t or 'casull' in t else 2.2), 1)
    return 'g_%.2f_%g_pistol_%s' % (d, L, rim)

def _mod_icon(e, n):
    # Prefer the displayed name. Don't feed compact IDs like ZLAmmo762x39mm
    # through the generic metric parser, which would see a different number.
    label = re.sub(r'\s+', '', n.replace('×', 'x'))
    for pattern, icon in MOD_NAMES:
        if pattern.search(label): return icon
    stem = re.fullmatch(r'(?:zl)?ammo(.+)', e)
    if stem:
        text = stem[1]
        for prefix, icon in MOD_IDS.items():
            if text.startswith(prefix) and re.fullmatch(
                    r'(?:p|hp|jhp(?:plus)?|jsp|jhc|jfp|ap(?:plus)?|armorpiercing|hollowpoint|surplus|junkrounds|'
                    r'match|incendiary|explosive|slug|000buckshot|dp|fn|lead\d+|600)?(?:handload)?', text[len(prefix):]):
                return icon
    return None

def _match(e, n):
    """a calibre from an EditorID / a name (lower case, cleaned), or None"""
    icon = _mod_icon(e, n)
    if icon: return icon
    for text in (n, e):
        m = re.search(METRIC, text.replace('×', 'x'))
        if m: return _metric(float(m.group(1)), int(m.group(2)), bool(m.group(3)))
    for text in (e, n):
        for pat, c in RULES:
            if re.search(pat, text): return c
    return _inch(n) or _inch(e)

def calibre(r):
    """(calibre, variant) or None for an AMMO record {'edid', 'name', 'casing': (EditorID, name) of the case it leaves}.
    None: keep its own model (energy cells, missiles, mini nukes, fuel, darts, nails, boxes of rounds, caseless, ...).
    Order: cartridges.ini [Map] / [MapByName]; not a single round -> None; the name / EditorID; the case it leaves
    (Case308, Hull12Ga, ...)."""
    if r.get('type', 'AMMO') != 'AMMO': return None
    e, n = _clean(r.get('edid')), _clean(r.get('name'))
    forced = USER['map'].get(e) or (USER['byname'].get(n) if n else None)
    if forced:
        if forced[0] == 'none': return None
        if forced[0] in CAL or forced[0].startswith('g_'): return forced
    if re.search(NOT_ROUND, e) or re.search(NOT_ROUND, n): return None
    cal = _match(e, n)
    if not cal and r.get('casing'):
        ce, cn = (_clean(x) for x in r['casing'])
        if not re.search(r'drained|cell|tank|fuel', ce + ' ' + cn): cal = _match(ce, cn)
    if not cal: return None
    var = ''
    vs = VARIANTS + (SHELL_VARIANTS if spec(cal)['kind'] == 'shell' else [])
    for pat, v in vs:
        if re.search(pat, e) or re.search(pat, n): var = v; break
    if cal == '9x39' and not var and re.search(r'\bsp[- ]?6\b', n): var = 'ap'
    if cal == '410ga' and not var and ('000buck' in e or '000buck' in n.replace(' ', '')): var = 'buck'
    return cal, var

# k8: the differences between calibres made a little larger than life, so two calibres do not share one silhouette at
# 84 px: case length / diameter, bullet out of the case / diameter, rifle neck / body (bottleneck) and rim width are
# each pushed away from the mean of their kind by the power EXAG (1 = true to life). Shells and grenades stay true.
EXAG = 1.6
MEAN = {'pistol': dict(case=2.45, out=0.75, neck=0.99), 'rifle': dict(case=4.55, out=1.30, neck=0.68)}

def _exag(c):
    m = MEAN.get(c['kind'])
    if not m or EXAG == 1: return c
    c = dict(c); D = c['D']
    push = lambda v, mean: v * min(1.3, max(0.75, (v / mean) ** (EXAG - 1)))   # mild: at most 30 % longer, 25 % shorter
    out = c['OAL'] - c['L']
    c['L'] = round(D * push(c['L'] / D, m['case']), 2)
    c['OAL'] = round(c['L'] + D * push(max(out, 0.1) / D, m['out']), 2)
    if c['kind'] == 'rifle':
        M = min(D * 0.92, D * push(c['M'] / D, m['neck']))
        c['B'] = round(c['B'] * M / c['M'], 2); c['M'] = round(M, 2)
    if c.get('rim') == 'rim' and c.get('R'):
        c['R'] = round(D + (c['R'] - D) * 1.6, 2)
    return c

def spec(cal):
    """the calibre's dimensions (k8: exaggerated, see EXAG): one of CAL, or 'g_<bullet mm>_<case mm>_<rifle|pistol>_<rim|groove>' made here"""
    return _exag(_spec(cal))

def _spec(cal):
    if cal in CAL: return CAL[cal]
    _, b, L, kind, rim = cal.split('_')
    B, L = float(b), float(L)
    if kind == 'rifle':
        D = B * 1.55; return dict(kind='rifle', L=L, D=D, S=D * 0.94, M=B * 1.12, B=B, OAL=L + B * 3.3, rim=rim,
                                  R=D * 1.15, nose='spitzer', jacket=COPPER)
    D = B * 1.06
    return dict(kind='pistol', L=L, D=D, M=D * 0.99, B=B, OAL=L + B * 1.2, rim=rim, R=D * 1.17,
                nose='flat' if rim == 'rim' else 'round', jacket=LEAD if L > 4 * B else COPPER)

def key(cal, var):
    """the picture's key: changes when the calibre's numbers change (cartridges.ini), so S.P.E.R.M. draws it again"""
    sig = zlib.crc32(repr(sorted((k, str(v)) for k, v in spec(cal).items())).encode()) & 0xFFFF
    return 'cartridge:%s:%s:%s:%04x' % (cal, var or '-', POSE, sig)

def pid(cal, var):
    return 'c%07x' % (zlib.crc32(key(cal, var).encode()) & 0xFFFFFFF)

# ---------------------------------------------------------------- cartridges.ini: the player's own calibres and mapping
USER = {'map': {}, 'byname': {}}
PROBLEMS = []            # lines of the ini files that name no calibre, for the player
COLOURS = {'brass': BRASS, 'copper': COPPER, 'lead': LEAD, 'steel': STEEL, 'nickel': NICKEL, 'alu': ALU, 'olive': OLIVE,
           'yellow': YELLOW, 'red': TIP_RED, 'blue': TIP_BLUE, 'black': BLACK}
NUM = ('L', 'D', 'S', 'M', 'B', 'OAL', 'R', 'head', 'case')
BASE = {'pistol': '9mm', 'rifle': '308', 'shell': '12ga', 'grenade': '40mm'}

def read_ini(path):
    """[Calibre] id = key=value ...   [Map] EditorID = calibre[,variant] | none   [MapByName] Item Name = (same)"""
    import os, sizes
    if not path or not os.path.isfile(path): return
    sec = ''
    for line in sizes.ini_lines(path):
        line = line.split(';', 1)[0].strip()
        if line.startswith('[') and line.endswith(']'): sec = line[1:-1].lower(); continue
        if '=' not in line: continue
        k, v = [x.strip() for x in line.split('=', 1)]
        if not k or not v: continue
        if sec == 'calibre':
            k = k.lower()
            f = dict(x.split('=', 1) for x in v.split() if '=' in x)
            kind = f.get('kind', CAL[k]['kind'] if k in CAL else 'pistol')
            c = dict(CAL.get(k) or CAL[BASE.get(kind, '9mm')]); c['kind'] = kind
            for fk, fv in f.items():
                if fk in NUM:
                    try: c[fk] = float(fv)
                    except ValueError: pass
                elif fk in ('jacket', 'body', 'band', 'cas'): c[fk] = COLOURS.get(fv.lower(), c.get(fk))
                elif fk in ('rim', 'nose', 'hull'): c[fk] = fv.lower()
            CAL[k] = c
        elif sec in ('map', 'mapbyname'):
            parts = [x.strip().lower() for x in v.split(',')]
            USER['map' if sec == 'map' else 'byname'][_clean(k)] = (parts[0], parts[1] if len(parts) > 1 else '')

def check_user():
    """[Map] lines with a calibre there is not (after every ini: a map may stand before its [Calibre]): said and left out"""
    for m in USER.values():
        for k, (cal, _) in list(m.items()):
            if cal == 'none' or cal in CAL or re.match(r'^g_\d+(\.\d+)?_\d+(\.\d+)?_(rifle|pistol)_\w+$', cal): continue
            PROBLEMS.append('cartridges: "%s=%s" - there is no calibre "%s"' % (k, cal, cal)); del m[k]

def default_paths(here):
    import os
    out = []
    for c in (os.path.join(here, 'cartridges.ini'),
              os.path.join(here, '..', '..', 'sack', 'config', 'FORESKIN', 'Addons', 'SACK', 'cartridges.ini')):
        if os.path.isfile(c): out.append(os.path.abspath(c)); break
    for c in (os.path.join(here, 'cartridges_local.ini'), os.path.join(here, '..', 'cartridges_local.ini')):
        if os.path.isfile(c): out.append(os.path.abspath(c)); break
    return out

def _load_defaults():
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    for p in default_paths(here): read_ini(p)
    check_user()

# ---------------------------------------------------------------- the mesh: profiles turned around Z
SEG = 40

def lathe(prof, color, spec=1.0, n=SEG, metal=0.0, **look):
    """prof: [(r, z, smooth), ...] bottom to top; a point with smooth=True shares its normal between its two segments,
    else the edge is sharp. One shape (dict like Nif.shapes3d's) with a flat colour. uv = (around 0..1, height in mm),
    for batch.shade_sperm's look: metal 0..1 (reflects the studio), look: wear 0..1 + seed (tarnish spots, dents),
    ribs N (ribbed hull), folds N (star crimp)."""
    ang = np.linspace(0, 2 * math.pi, n + 1)
    ca, sa = np.cos(ang), np.sin(ang)
    seg_n = []
    for (r0, z0, _), (r1, z1, _) in zip(prof, prof[1:]):
        dr, dz = r1 - r0, z1 - z0
        l = math.hypot(dr, dz) or 1.0
        seg_n.append((dz / l, -dr / l))                   # (radial, z) outward
    V, N, T, UV = [], [], [], []
    for i, ((r0, z0, _), (r1, z1, sm1)) in enumerate(zip(prof, prof[1:])):
        sm0 = prof[i][2]
        if math.hypot(r1 - r0, z1 - z0) < 1e-9: continue
        def nrm(j, at_start):
            a = seg_n[j]
            k = j - 1 if at_start else j + 1
            share = (sm0 if at_start else sm1) and 0 <= k < len(seg_n)
            if share:
                b = seg_n[k]; a = (a[0] + b[0], a[1] + b[1])
            l = math.hypot(*a) or 1.0
            return a[0] / l, a[1] / l
        n0, n1 = nrm(i, True), nrm(i, False)
        base = len(V)
        for (r, z, (nr, nz)) in ((r0, z0, n0), (r1, z1, n1)):
            for j, (c, s) in enumerate(zip(ca, sa)):
                V.append((r * c, r * s, z)); N.append((nr * c, nr * s, nz)); UV.append((j / n, z))
        for k in range(n):
            a0, a1 = base + k, base + k + 1
            b0, b1 = a0 + n + 1, a1 + n + 1
            T.append((a0, a1, b1)); T.append((a0, b1, b0))
    N = np.array(N, float)
    if look.get('wear'):                              # dents: the normals pushed about a little, the same every time
        rng = np.random.default_rng(look.get('seed', 0))
        N = N + rng.normal(0, 0.10 * look['wear'], N.shape)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    return dict(v=np.array(V, float), n=N, uv=np.array(UV, float), tris=np.array(T, np.int64), tex='', alpha=False,
                path='cartridge', color=np.array(color, np.float32), spec=spec, metal=metal, look=look)

def fine(prof, k=6):
    """straight segments cut into k (so per-vertex dents have somewhere to show)"""
    out = [prof[0]]
    for a, b in zip(prof, prof[1:]):
        for j in range(1, k):
            t = j / k; out.append([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, True])
        out.append(b)
    return out

METAL = {BRASS: 1.0, BRASS_DULL: 0.75, NICKEL: 1.0, COPPER: 0.9, LEAD: 0.35, STEEL: 0.25, ALU: 0.8}

def nose_profile(R, z0, length, kind, meplat=0.0, steps=14):
    """the bullet's nose from radius R at z0 up to the tip (r = meplat, then a flat top to 0)"""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        if kind == 'spitzer':                          # tangent ogive: d from the nose's base, r(d) = sqrt(rho^2 - d^2) + R - rho
            rho = (R * R + length * length) / (2 * R)
            r = max(0.0, math.sqrt(max(rho * rho - (length * t) ** 2, 0.0)) + R - rho)
        else:                                          # round: half an ellipse
            r = R * math.sqrt(max(1 - t * t, 0.0))
        pts.append([max(r, meplat), z0 + length * t, True])
    # cut at the meplat: the first point at the meplat ends the curve
    out = []
    for p in pts:
        out.append(p)
        if p[0] <= meplat + 1e-9: break
    out[0][2] = False
    out[-1][2] = False
    return out

def bullet(c, var, z0):
    """shapes of the bullet from the case mouth (z0) to OAL"""
    R = c['B'] / 2
    total = c['OAL'] - z0
    nose = c['nose']
    jacket = c['jacket']
    if var == 'hp' and nose in ('round', 'spitzer'): nose = 'flat'
    if var == 'junk' and jacket is COPPER: jacket = LEAD
    nl = total * (0.75 if nose == 'spitzer' else 0.55)
    bearing = total - nl
    meplat = {'flat': 0.55, 'round': 0.0, 'spitzer': 0.0}[nose] * R
    if var == 'hp': meplat = max(meplat, 0.6 * R)
    soft = var == 'sp' and jacket is COPPER           # soft point: the lead core shows at the tip
    if var == 'sp' and not soft: meplat = max(meplat, 0.55 * R)
    if soft and nose == 'flat': meplat = 0.35 * R
    base = [[R, z0, False]]
    if c['kind'] == 'rifle' and bearing > 1.2 and jacket is COPPER:            # cannelure: a rolled groove just above the case mouth
        zc = z0 + min(0.45 * bearing, 0.25 * R + 0.6); w = max(0.18, 0.05 * R)
        base += [[R, zc - w, False], [R * 0.94, zc, False], [R, zc + w, False]]
    base += [[R, z0 + bearing, nose == 'spitzer']]
    curve = nose_profile(R, z0 + bearing, nl, 'spitzer' if nose == 'spitzer' else 'round', meplat)
    shapes = []
    tip_col = {'ap': BLACK, 'incendiary': TIP_BLUE, 'explosive': TIP_RED, 'tracer': TIP_GREEN,
               'flechette': HULL['purple']}.get(var)
    if var == 'sp': tip_col = LEAD if soft else NICKEL  # light accent when the base icon already has a grey tip
    jm, js = METAL.get(jacket, 0.3), 1.3 if jacket is COPPER else 0.7
    if tip_col:                                       # a painted tip (the last half of the nose) or the soft point's lead
        pistol = c['kind'] != 'rifle'                # a short pistol nose: the paint / lead on (nearly) all of it
        cut = max(1, int(len(curve) * ((0.05 if pistol else 0.18) if soft else (0.0 if pistol else 0.22))))     # (k7: the paint on 3/4 of the nose - readable at 84 px)
        if pistol:                                   # (k7) only the bullet's side shows in pose 'head': all of it
            tip = [[p[0], p[1], p[2]] for p in base + curve[1:]]
        else:
            shapes.append(lathe(base + curve[1:cut + 1], jacket, js, metal=jm))
            tip = [[p[0], p[1], p[2]] for p in curve[cut:]]
        tip[0][2] = False
        if meplat > 0: tip.append([0.0, tip[-1][1], False])
        shapes.append(lathe(tip, tip_col, 0.7 if soft else 0.6, metal=0.35 if soft else 0.1))
    else:
        prof = base + curve[1:]
        if meplat > 0: prof.append([0.0, prof[-1][1], False])
        shapes.append(lathe(prof, jacket, js, metal=jm))
    if var == 'hp':                                   # the hollow: a dark dimple in the flat nose
        zt = c['OAL']
        shapes.append(lathe([[meplat * 0.88, zt + 0.01, False], [meplat * 0.35, zt - 0.6 * R, True], [0.0, zt - 0.7 * R, False]],
                            HOLLOW, 0.2))
    return shapes

def case_base(c):
    """rim / extractor groove: the profile points from the centre of the base up to the start of the body"""
    D = c['D'] / 2
    if c['rim'] == 'rim':
        R = c['R'] / 2; h = max(1.0, 0.11 * c['D']); b = 0.18 * h
        return [[0.0, 0.0, False], [R - b, 0.0, False], [R, b, False], [R, h - b, False], [R - b, h, False], [D, h, False]]
    h = 0.12 * c['D']; g = 0.08 * c['D']; b = 0.25 * h
    return [[0.0, 0.0, False], [D * 0.99 - b, 0.0, False], [D * 0.99, b, False], [D * 0.99, h, False],
            [D * 0.80, h + 0.15 * g, False], [D * 0.80, h + g, False], [D, h + 2.0 * g, False]]

# the primer's sealant ring by load (k7: a mark on the case head, now that the head shows) - else dark
RING = {'ap': (0.55, 0.20, 0.70), 'hp': (0.80, 0.12, 0.10), 'tracer': TIP_GREEN, 'incendiary': TIP_BLUE,
        'explosive': (0.95, 0.75, 0.10)}

def primer(c, col, var=''):
    """the primer cup in the case head - its pocket ring dark, or coloured by the load (RING)"""
    P = 0.22 * c['D']
    ring = RING.get(var)
    return [lathe([[0.0, -0.04, False], [P, -0.04, False]], col, 1.2, metal=1.0),
            lathe([[P, -0.03, False], [P * (1.30 if ring else 1.12), -0.03, False]], ring or HOLLOW, 0.4 if ring else 0.2)]

# Inventory art direction only. Fraction of the padded tile, transverse stretch, brass finish.
# Similar silhouettes get different visual weights even with the same load paint or no text.
GOLD = (0.88, 0.70, 0.33)
PALE = (0.82, 0.74, 0.55)
UMBER = (0.68, 0.43, 0.24)
KHAKI = (0.61, 0.59, 0.34)
ROSE = (0.81, 0.49, 0.34)
DISPLAY = {
    '22lr':   (0.70, 0.91, PALE),  '9mm':    (0.76, 0.92, GOLD),
    '10mm':   (0.86, 0.88, KHAKI), '45auto': (0.81, 1.10, ROSE),
    '127mm':  (0.94, 1.17, PALE),  '38spl':  (0.79, 0.88, KHAKI),
    '357':    (0.91, 0.97, GOLD),  '44spl':  (0.84, 1.15, BRASS),
    '44mag':  (0.97, 1.14, ROSE),  '45lc':   (0.93, 0.93, UMBER),
    '4570':   (1.00, 1.21, GOLD),  '5mm':    (0.76, 1.14, KHAKI),
    '556':    (0.86, 0.92, PALE),  '22250':  (0.91, 1.00, ROSE),
    '308':    (0.94, 1.09, GOLD),  '50mg':   (1.00, 1.39, (0.92, 0.76, 0.295)),
    '12ga':   (0.98, 1.08, BRASS), '20ga':   (0.85, 0.95, BRASS),
    '25mm':   (0.76, 0.94, BRASS), '40mm':   (1.00, 1.13, BRASS),
}

# Inventory art for CaliberX / CaliberZL. Borrow an existing icon silhouette, then
# set its tile fill, width and finish. No plugin files or game assets are bundled.
# Names are matched without spaces. EditorID stems cover translated display names.
MOD_ART = [
    # id          template  fill  width finish  display name pattern          Ammo / ZLAmmo stems
    ('9x18',       '9mm',    .70, 1.03, KHAKI, r'9x18',                      '9x18mm'),
    ('9x39',       '5mm',    .86, 1.26, UMBER, r'9x39',                      '9x39mm 9x39'),
    ('762x25',     '5mm',    .72, 1.19, PALE,  r'7\.62x25',                  '762x25mm 762x25'),
    ('762x39',     '308',    .86, 1.24, ROSE,  r'7\.62x39',                  '762x39mm 762x39'),
    ('762x54r',    '308',    .99, 1.02, KHAKI, r'7\.62x54(?:mm)?r(?:immed)?','762x54r 762r'),
    ('545x39',     '556',    .81, 1.03, KHAKI, r'5\.45x39',                  '545x39mm 545x39'),
    ('127x42',     '10mm',   .93,  .92, GOLD,  r'12\.7x42',                  '127x42mm'),
    ('127x55',     '9mm',   1.00,  .76, PALE,  r'12\.7x55',                  '127x55mm'),
    ('40sw',       '10mm',   .79,  .94, ROSE,  r'\.40s&?w',                  '40sw'),
    ('410ga',      '20ga',   .82,  .72, BRASS, r'\.?410(?:bore|ga(?:uge)?)', '410ga'),
    ('338lapua',   '308',    .99, 1.19, PALE,  r'\.338lapua',                '338lapua 338'),
    ('408chey',    '50mg',  1.00, 1.32, ROSE,  r'\.408chey(?:tac)?',         '408cheytac 408'),
    ('3006',       '556',    .98, 1.08, BRASS, r'\.30-06',                   '3006'),
    ('300blk',     '5mm',    .81, 1.17, GOLD,  r'\.300(?:blackout|blk)',      '300blk'),
    ('57x28',      '556',    .74, 1.14, GOLD,  r'5\.7x28',                   '57x28mm 57x28'),
    ('46x30',      '556',    .76,  .86, ROSE,  r'4\.6x30',                   '46x30mm'),
    ('458socom',   '5mm',    .92, 1.56, UMBER, r'\.458socom',                '458socom'),
    ('30carbine',  '10mm',   .81,  .71, GOLD,  r'\.30carbine',               '30carbine'),
    ('3030',       '22250',  .88,  .99, GOLD,  r'\.30-30',                   '3030'),
    ('32sw',       '38spl',  .71, 1.19, ROSE,  r'\.32s&?w',                  '32sw'),
    ('32acp',      '9mm',    .70,  .80, UMBER, r'\.32acp',                   '32caliber 32junkrounds'),
    ('300win',     '50mg',   .96, 1.17, GOLD,  r'\.300winmag(?:num)?',       '300win'),
    ('303brit',    '308',    .92, 1.01, UMBER, r'\.303brit(?:ish)?',         '303british 303'),
    ('375hh',      '308',   1.00, 1.34, GOLD,  r'\.375h&?h',                 '375hhmagnum'),
    ('380acp',     '45auto', .73,  .88, PALE,  r'\.380acp',                  '380'),
    ('4070',       '4570',   .91,  .97, PALE,  r'\.40-70',                   '4070'),
    ('416barrett', '50mg',  1.00, 1.22, KHAKI, r'\.416barrett',              '416barrett'),
    ('444marlin',  '357',    .98,  .87, ROSE,  r'\.444marlin',               '444'),
    ('454casull',  '44mag',  .94, 1.02, PALE,  r'\.454casull',               '454'),
    ('460rowland', '10mm',   .88, 1.07, UMBER, r'\.460rowland',              '460rowland'),
    ('50ae',       '127mm',  .89, 1.24, GOLD,  r'\.50(?:actionexpress|ae)',  '50ae'),
    ('500sw',      '44mag', 1.00, 1.34, UMBER, r'\.500s&?w',                 '500sw'),
    ('5070',       '4570',   .98, 1.39, ROSE,  r'\.50-70',                   '5070'),
    ('65grendel',  '22250',  .85,  .95, PALE,  r'6\.5(?:mm)?grend[ae]l',     '65grendal 65grendel'),
    ('68spc',      '308',    .88, 1.03, GOLD,  r'6\.8(?:mm)?spc',            '68spc'),
    ('75x55',      '556',    .92, 1.02, PALE,  r'7\.5x55',                   '75x55'),
    ('8x57',       '308',    .96, 1.13, ROSE,  r'8x57',                      '8x57'),
    ('9x25',       '10mm',   .83,  .83, PALE,  r'9x25',                      '9x25mmdillon'),
    ('14mm',       '127mm',  .98, 1.26, ROSE,  r'14mm',                      '14mm'),
    ('455webley',  '44spl',  .82, 1.03, PALE,  r'\.455webley',               '455webley'),
    ('20x102',     '50mg',  1.00, 1.68, KHAKI,  r'\.?20x102',                 '20x102mm'),
]
MOD_NAMES, MOD_IDS = [], {'762x51mm': '308'}
for icon, base, fill, width, tone, pattern, stems in MOD_ART:
    CAL[icon] = dict(CAL[base])
    DISPLAY[icon] = fill, width, tone
    MOD_NAMES.append((re.compile(r'(?<![\d.])(?:' + pattern + r')(?!\d)'), icon))
    for stem in stems.split(): MOD_IDS[stem] = icon
CAL['410ga']['hull'] = 'blue'

def display_profile(cal):
    if cal in DISPLAY: return DISPLAY[cal]
    # Mod icons: compress the range, keeping small items legible and the largest inside the tile.
    c = _spec(cal)
    length = c.get('OAL', c.get('L'))
    fill = min(1.0, max(0.70, 0.88 + 0.20 * math.log(max(length, 1) / 50)))
    stretch = min(1.45, max(0.88, 1.0 + 0.04 * (c['D'] - 10)))
    tones = (BRASS, PALE, UMBER, KHAKI, GOLD, ROSE)
    return fill, stretch, tones[zlib.crc32(cal.encode()) % len(tones)]

def shapes(cal, var=''):
    fill, stretch, tone = display_profile(cal)
    out = _mesh(cal, var, tone)
    # Stretch the finished art before posing. Transform normals by the inverse transpose.
    for s in out:
        s['v'][:, :2] *= stretch
        s['n'][:, :2] /= stretch
        s['n'] /= np.maximum(np.linalg.norm(s['n'], axis=1, keepdims=True), 1e-9)
        s['icon_fill'] = fill
    return out

def _mesh(cal, var, tone):
    c = spec(cal)
    if cal == '50mg' and c['kind'] == 'rifle':
        # Keep the break in the silhouette readable at 84 px, even in single-colour variants.
        c = dict(c, S=c['S'] * 1.08, M=c['M'] * 0.88, B=c['B'] * 0.88)
    if c['kind'] == 'shell': return shell(c, var)
    if c['kind'] == 'grenade': return grenade(c, var)
    col = {'junk': BRASS_DULL, 'surplus': STEEL}.get(var, NICKEL if var == 'hp' and c['kind'] != 'rifle' else tone)   # load finishes take priority
    shine = 0.8 if var in ('junk', 'surplus') else 1.6
    seed = zlib.crc32(('%s:%s' % (cal, var)).encode()) & 0xFFFFFFF
    look = dict(wear=0.9, seed=seed) if var == 'junk' else dict(wear=0.15, seed=seed) if var == 'surplus' else {}
    prof = case_base(c)
    D, M, L = c['D'] / 2, c['M'] / 2, c['L']
    k = 0.7 if c['kind'] == 'rifle' else 0.9         # the crimp: the mouth rolled in a little
    if c['kind'] == 'rifle':
        S = c['S'] / 2
        zs = L * 0.80; zn = L * 0.86
        prof += [[S, zs, False], [M, zn, False], [M, L - k, False], [M * 0.97, L, False]]
    else:
        prof += [[M, L - k, False], [M * 0.97, L, False]]
    prof += [[c['B'] / 2, L, False]]                  # the mouth's edge
    if look: prof = fine(prof)
    out = [lathe(prof, col, shine, metal=METAL.get(col, 1.0), **look)]
    out += primer(c, NICKEL if col is NICKEL else BRASS, var)
    out += bullet(c, var, L)
    return out

def shell(c, var):
    hull = HULL[c['hull']]
    paint = {'slug': 'green', 'magnum': 'black', 'dragon': 'orange', 'flechette': 'purple', 'pulse': 'blue',
             'coin': 'bronze', 'bean': 'yellow', 'explosive': 'crimson', 'buck': 'bronze'}
    hull = HULL.get(paint.get(var), hull)
    R, D, L, hd = c['R'] / 2, c['D'] / 2, c['L'], c['head']
    head = [[0.0, 0.0, False], [R, 0.0, False], [R, 1.4, False], [D + 0.25, 1.4, False], [D + 0.25, hd, False], [D, hd, False]]
    body = [[D, hd, False], [D, L - 2.5, True], [D * 0.93, L - 0.8, True], [D * 0.80, L, False]]
    top = [[D * 0.80, L, False], [D * 0.35, L - 0.9, True], [0.0, L - 1.6, False]]       # the star crimp, folded in
    P = 0.16 * c['D']
    return [lathe(head, BRASS, 1.6, metal=1.0), lathe(fine(body, 4), hull, 0.5, ribs=20, **(dict(wear=0.9, seed=7) if var == 'junk' else {})), lathe(top, hull, 0.4, folds=6),
            lathe([[0.0, -0.04, False], [P, -0.04, False]], NICKEL, 1.2, metal=1.0),       # the primer, its pocket ring dark
            lathe([[P, -0.03, False], [P * 1.18, -0.03, False]], HOLLOW, 0.2)]

def grenade(c, var):
    R, cl, oal = c['D'] / 2, c['case'], c['OAL']
    body = {'plasma': (0.25, 0.60, 0.25), 'pulse': (0.25, 0.40, 0.75),
            'bean': YELLOW, 'slug': HULL['green'], 'explosive': HULL['crimson']}.get(var, c['body'])
    band = {'incendiary': TIP_RED, 'plasma': (0.6, 0.95, 0.5), 'pulse': (0.6, 0.8, 1.0)}.get(var, c['band'])
    case = [[0.0, 0.0, False], [R * 1.04, 0.0, False], [R * 1.04, 0.07 * R, False], [R, 0.1 * R, False], [R, cl, False]]
    p = oal - cl
    z1 = cl + 0.18 * p; z2 = z1 + 0.08 * p; zd = cl + 0.45 * p
    lower = [[R, cl, False], [R * 0.98, z1, False]]
    mid = [[R * 0.98, z1, False], [R * 0.98, z2, False]]
    dome = [[R * 0.98, z2, False], [R * 0.98, zd, True]]
    steps = 12
    for i in range(1, steps + 1):
        t = i / steps
        dome.append([R * 0.98 * math.sqrt(max(1 - t * t, 0)), zd + (oal - zd) * t, True])
    dome[-1][2] = False
    P = 0.12 * c['D']
    return [lathe(case, c['cas'], 1.4, metal=0.8), lathe(lower, body, 0.5), lathe(mid, band, 0.5), lathe(dome, body, 0.5),
            lathe([[0.0, -0.04, False], [P, -0.04, False]], BRASS, 1.2, metal=1.0),        # the primer, its pocket ring dark
            lathe([[P, -0.03, False], [P * 1.2, -0.03, False]], HOLLOW, 0.2)]

# ---------------------------------------------------------------- poses: the round is turned, the camera stays
def _rot(axis, deg):
    a = np.asarray(axis, float); a /= np.linalg.norm(a); t = math.radians(deg)
    c, s = math.cos(t), math.sin(t); x, y, z = a
    return np.array([[c + x*x*(1-c), x*y*(1-c) - z*s, x*z*(1-c) + y*s], [y*x*(1-c) + z*s, c + y*y*(1-c), y*z*(1-c) - x*s],
                     [z*x*(1-c) - y*s, z*y*(1-c) + x*s, c + z*z*(1-c)]])

POSES = {
    'upright':  _rot((1, 0, 0), -18),                                   # standing, the top tipped towards the camera
    'diagonal': _rot((0, 1, 0), 42) @ _rot((1, 0, 0), -16),             # lying across the cell, tip to the top right
    'head':     _rot((0, 1, 0), 42) @ _rot((1, 0, 0), -35),             # the same, its head 35 deg to the camera (primer seen)
    'lying':    _rot((1, 0, 0), -22) @ _rot((0, 0, 1), -28) @ _rot((0, 1, 0), 90),   # on its side, base towards us
}
POSE = 'head'                          # 2026-12-13 owner's pick (c): the primer shows

def posed(shp, pose=None):
    R = POSES[pose or POSE]
    out = []
    for s in shp:
        t = dict(s); t['v'] = s['v'] @ R.T; t['n'] = s['n'] @ R.T
        out.append(t)
    return out

def view(pose=None):
    """camera: image right = X, image up = Z (looking along +Y)"""
    return np.array([1.0, 0, 0]), np.array([0, 0, 1.0])

def measure(cal, var, pose=None):
    """like batch.measure: (shapes, h, u, sx, sy)"""
    shp = posed(shapes(cal, var), pose)
    h, u = view(pose)
    P = np.vstack([s['v'] for s in shp])
    X, Y = P @ h, P @ u
    return shp, h, u, X.max() - X.min(), Y.max() - Y.min()

_load_defaults()                       # the shipped cartridges.ini, then the player's cartridges_local.ini

if __name__ == '__main__':
    import os, sys
    from PIL import Image, ImageDraw
    HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, HERE)
    import importlib.util
    sp = importlib.util.spec_from_file_location('item_batch', os.path.join(HERE, 'batch.py'))
    ib = importlib.util.module_from_spec(sp); sp.loader.exec_module(ib)
    cals = [(c, '') for c in CAL] + [('308', 'ap'), ('308', 'tracer'), ('357', 'sp'), ('12ga', 'coin'), ('9mm', 'hp'), ('556', 'surplus'), ('10mm', 'junk'), ('12ga', 'slug'),
                                     ('40mm', 'incendiary'), ('50mg', 'incendiary'), ('12ga', 'dragon'), ('25mm', 'plasma')]
    cals += [(calibre(dict(edid='', name=n))[0], calibre(dict(edid='', name=n))[1]) for n in (   # mod calibres, made from the name
        '5.45x39mm (7N10, AP)', '5.7x28mm (FMJ)', '7.62x54R (FMJ)', '.338 Lapua Magnum', '.40 S&W (JFP)', '.500 S&W',
        '.30-30 (FN)', '.50-70 Gov\'t')]
    cell = 2 * ib.PX
    sheet = Image.new('RGB', (len(POSES) * (cell + 10) + 140, len(cals) * (cell + 10) + 30), (28, 30, 32))
    d = ImageDraw.Draw(sheet)
    for j, p in enumerate(POSES): d.text((140 + j * (cell + 10), 8), p, fill=(220, 220, 220))
    for i, (c, v) in enumerate(cals):
        d.text((8, 20 + i * (cell + 10) + cell // 2), '%s %s' % (c.replace('_pistol', '\npistol').replace('_rifle', '\nrifle'), v), fill=(220, 220, 220))
        for j, p in enumerate(POSES):
            shp, h, u, sx, sy = measure(c, v, p)
            img = ib.picture(shp, h, u, sx, sy, 1, 1, None).resize((cell, cell), Image.LANCZOS)
            x, y = 140 + j * (cell + 10), 20 + i * (cell + 10)
            d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(58, 61, 64), outline=(90, 94, 98))
            sheet.paste(img, (x, y), img)
    out = os.path.join(HERE, '_work', 'cartridges.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out); print(out)
