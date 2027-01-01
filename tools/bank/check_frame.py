#!/usr/bin/env python3
"""B.A.N.K. frame check (M7). Run it before handing a gen_frame.py pass back.

    python3 check_frame.py            # in the repo: checks bank/menus/prefabs/BANK + bank/Config/.../BANK
    python3 check_frame.py FOLDER     # hand-off folder: Frame_A.xml Frame_C.xml Style_A.ini Style_C.ini side by side
                                      # (python3 gen_frame.py FOLDER writes them there)

It enforces only the rules that keep the game working:
  - files are ASCII with CRLF line ends; the XML parses
  - no <target> anywhere; sibling tile names unique
  - fonts 1 - 8; textures: vanilla interface\\..., white.dds, or FORESKIN\\Addons\\BANK\\icons\\<name>.dds
  - every tile and trait the scripts read or write exists (REQUIRED below), with the pools: T and S grids 80 cells
    C0..C79, deal grid D 45 cells C0..C44, each cell with B I P N Sw and the traits _w _h _ix _iy _iw _ih
    (T and S cells also with every tile of Grid.gek's runtime slot: Mm, the weapon-mod mark, since 1.1.4)
  - Style_<X>.ini has [Runtime] and every [Layout] key, whole numbers > 0, every area inside the 1640 x 880 frame
  - the click-area tiles sit exactly on their layout rectangles (TbB TbS TbC Deal EscB StQ, grids T S D, filters)
Everything else (positions, sizes, colours, new tiles, decoration inside cells) is free.
Exit code 0 = OK.
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

FRAME_W, FRAME_H = 1640, 880
LAYOUT_KEYS = (
    'BuyX', 'BuyY', 'BuyW', 'BuyH', 'SellX', 'SellY', 'SellW', 'SellH', 'ClearX', 'ClearY', 'ClearW', 'ClearH',
    'DealX', 'DealY', 'DealW', 'DealH', 'LeaveX', 'LeaveY', 'LeaveW', 'LeaveH',
    'SearchX', 'SearchY', 'SearchW', 'SearchH', 'SearchClearW',
    'TZoneX', 'TZoneY', 'TZoneW', 'TZoneH', 'SZoneX', 'SZoneY', 'SZoneW', 'SZoneH',
    'DZoneX', 'DZoneY', 'DZoneW', 'DZoneH',
    'TGridX', 'TGridY', 'TCell', 'SGridX', 'SGridY', 'SCell', 'DGridX', 'DGridY', 'DCell',
    'TFiltX', 'SFiltX', 'FiltY', 'FiltPitch', 'FiltW', 'FiltH',
)
# Paths under BarterMenu/BANK the scripts use (a trailing name may be a trait of the tile before it).
REQUIRED = '''
_bm _dg _disc _dj _dn _ds _dx _dy _hz _md _mp _on _ox _oy _pc _quit _rq _sm _sp _st _tab
_tc _tk
D/_hj D/Hv
DlCap DlSum DlTot DlT DlWarn Info Ttl Hov Gh Gh/_w Gh/_h Gh/I
T T/_cnt T/_ft T/_hf T/_hj T/_pg T/_pgn T/Hv TPg TFOn
S S/_cnt S/_ft S/_hf S/_hj S/_pg S/_pgn S/Hv SPg SFOn
StQ StQt StQx TbOn
'''.split()
TEXT_TILES = ('DlCap', 'DlSum', 'DlTot', 'DlWarn', 'Info', 'Ttl', 'TPg', 'SPg', 'StQt')
CELL_KIDS = ('B', 'I', 'P', 'N', 'Sw')
# 1.1.4: the trader's and the player's cells (T, S) also hold every tile of Grid.gek's runtime slot: the game builds the grids
# from this frame and Grid.gek only runs without it, so a tile added there alone is never shown (the weapon-mod mark Mm of
# 1.1.2 / 1.1.3, found by the self test of 2027-01-01). Read from Grid.gek itself.
MARK_TEXTURES = ('foreskin\\prompt\\none.dds',) + tuple('foreskin\\addons\\bank\\mods_%d.dds' % i for i in (1, 2, 3))


def runtime_kids(grid_gek):
    """the names of the tiles in one runtime slot of Grid.gek (its <rect name=%qC%g%q> ... </rect>)"""
    if not grid_gek.exists():
        return ()
    t = grid_gek.read_text(encoding='latin-1')
    i = t.find('<rect name=%qC%g%q>')
    j = t.find('</rect>', i)
    return tuple(re.findall(r'<(?:image|text|rect) name=%q(\w+)%q>', t[i:j])) if i >= 0 and j > i else ()
CELL_TRAITS = ('_w', '_h', '_ix', '_iy', '_iw', '_ih')


def find(node, name):
    for c in node:
        if c.get('name') == name:
            return c
    return None


def has(node, path):
    for part in path.split('/'):
        nxt = find(node, part)
        if nxt is None:
            return node.find(part) is not None  # a trait of the last tile
        node = nxt
    return True


def num(node, tag):
    e = node.find(tag)
    if e is None or e.text is None or list(e):
        return None
    try:
        return float(e.text)
    except ValueError:
        return None


def check_text(path, errors):
    raw = path.read_bytes()
    try:
        raw.decode('ascii')
    except UnicodeDecodeError:
        errors.append(f'{path.name}: not ASCII')
    if b'\n' in raw.replace(b'\r\n', b''):
        errors.append(f'{path.name}: line ends must be CRLF')
    return raw.decode('ascii', 'replace')


def read_ini(text):
    out, sec = {}, None
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(';'):
            continue
        m = re.match(r'\[(.+)\]$', line)
        if m:
            sec = m.group(1)
            out[sec] = {}
        elif '=' in line and sec:
            k, v = line.split('=', 1)
            out[sec][k.strip()] = v.strip()
    return out


def check_style(key, xml_path, ini_path, icons, grid_kids=()):
    errors = []
    text = check_text(xml_path, errors)
    try:
        root = ET.fromstring(re.sub(r'<!--.*?-->', '', text, flags=re.S))
    except ET.ParseError as e:
        return [f'{xml_path.name}: XML does not parse: {e}']
    if root.get('name') != 'BANK':
        errors.append(f'{xml_path.name}: the root tile must be <rect name="BANK">')

    for node in root.iter():
        if node.tag == 'target':
            errors.append(f'{xml_path.name}: <target> is not allowed')
        names = [c.get('name') for c in node if c.get('name')]
        dup = sorted({n for n in names if names.count(n) > 1})
        if dup:
            errors.append(f'{xml_path.name}: duplicate tile names under {node.get("name")}: {dup}')
        if node.tag == 'text':
            f = num(node, 'font')
            if f is None or not 1 <= f <= 8:
                errors.append(f'{xml_path.name}: text {node.get("name")}: font must be 1 - 8')
        if node.tag == 'image':
            fe = node.find('filename')
            fn = (fe.text or '') if fe is not None else ''
            low = fn.lower()
            ok = low.startswith('interface\\') or low.endswith('white.dds')
            if node.get('name') == 'Mm' and low in MARK_TEXTURES:
                ok = True   # 1.1.4: the weapon-mod mark's own pictures (ModMark.gek sets them)
            if fe is not None and not fn.strip() and fe.find('copy') is not None:
                ok = True   # a filename copied from another tile (the picture's size probe, Fd)
            if low.startswith('foreskin\\addons\\bank\\icons\\'):
                name = fn.split('\\')[-1][:-4]
                ok = icons is None or name in icons
                if not ok:
                    errors.append(f'{xml_path.name}: image {node.get("name")}: icon {name}.dds does not exist')
                    ok = True
            if not ok:
                errors.append(f'{xml_path.name}: image {node.get("name")}: texture {fn!r} not allowed')

    for p in REQUIRED:
        if not has(root, p):
            errors.append(f'{xml_path.name}: missing BANK/{p} (the scripts use it)')
    for t in TEXT_TILES:
        n = find(root, t)
        if n is not None and n.tag != 'text':
            errors.append(f'{xml_path.name}: {t} must be a <text> tile')
    # owner fix 18:47x: the deal grid has 5 x D/_dr cells (style A 8 rows = 40, C 9 = 45)
    dg = find(root, 'D')
    dr = dg.find('_dr') if dg is not None else None
    dcount = 5 * int(float(dr.text)) if dr is not None and dr.text else 45
    for grid, count in (('T', 80), ('S', 80), ('D', dcount)):
        g = find(root, grid)
        if g is None:
            errors.append(f'{xml_path.name}: grid {grid} missing')
            continue
        for k in range(count):
            c = find(g, f'C{k}')
            if c is None:
                errors.append(f'{xml_path.name}: {grid}/C{k} missing')
                break
            kids = CELL_KIDS + (tuple(x for x in grid_kids if x not in CELL_KIDS) if grid in ('T', 'S') else ())
            miss = [x for x in kids if find(c, x) is None] + [x for x in CELL_TRAITS if c.find(x) is None]
            if miss:
                errors.append(f'{xml_path.name}: {grid}/C{k} lacks {miss}')
                break

    # layout
    ini_text = check_text(ini_path, errors)
    ini = read_ini(ini_text)
    if 'Runtime' not in ini:
        errors.append(f'{ini_path.name}: no [Runtime] section')
    lay = ini.get('Layout', {})
    L = {}
    for k in LAYOUT_KEYS:
        v = lay.get(k)
        if v is None or not re.fullmatch(r'\d+', v) or int(v) <= 0:
            errors.append(f'{ini_path.name}: [Layout] {k} must be a whole number > 0 (is {v!r})')
        else:
            L[k] = int(v)
    if len(L) != len(LAYOUT_KEYS):
        return errors

    # owner fix 18:29x: the frame size comes from the BANK rect (style A 1680 x 872, C 1640 x 880)
    m = re.search(r'<rect name="BANK">.*?<width>(\d+)</width><height>(\d+)</height>', xml_path.read_text(errors='replace'))
    FRAME_W, FRAME_H = (int(m.group(1)), int(m.group(2))) if m else (1640, 880)

    def inside(label, x, y, w, h):
        if x < 0 or y < 0 or x + w > FRAME_W or y + h > FRAME_H:
            errors.append(f'{ini_path.name}: {label} ({x}, {y}, {w} x {h}) leaves the {FRAME_W} x {FRAME_H} frame')

    for k in ('Buy', 'Sell', 'Clear', 'Deal', 'Leave', 'Search', 'TZone', 'SZone', 'DZone'):
        inside(k, L[k+'X'], L[k+'Y'], L[k+'W'], L[k+'H'])
    if L['SearchClearW'] > L['SearchW']:
        errors.append(f'{ini_path.name}: SearchClearW wider than SearchW')
    for g, cols, rows in (('T', 10, 13), ('S', 10, 13), ('D', 5, 9)):
        inside(f'grid {g}', L[g+'GridX'], L[g+'GridY'], cols*L[g+'Cell'] + 10, rows*L[g+'Cell'])
    for side in 'TS':
        inside(f'{side} filters', L[side+'FiltX'], L['FiltY'], L['FiltW'], 5*L['FiltPitch'] + L['FiltH'])
    if L['FiltPitch'] < L['FiltH']:
        errors.append(f'{ini_path.name}: FiltPitch < FiltH (filter buttons overlap)')

    # the click-area tiles on their rectangles
    def at(name, x, y, w=None, h=None):
        n = find(root, name)
        if n is None:
            errors.append(f'{xml_path.name}: {name} missing')
            return
        got = [num(n, t) for t in ('x', 'y', 'width', 'height')]
        want = [x, y, w, h]
        if any(wv is not None and gv != wv for gv, wv in zip(got, want)):
            errors.append(f'{xml_path.name}: {name} is at {got}, the layout says {want}')

    for name, k in (('TbB', 'Buy'), ('TbS', 'Sell'), ('TbC', 'Clear'), ('Deal', 'Deal'), ('EscB', 'Leave'),
                    ('StQ', 'Search')):
        at(name, L[k+'X'], L[k+'Y'], L[k+'W'], L[k+'H'])
    for g in 'TSD':
        at(g, L[g+'GridX'], L[g+'GridY'])
    for side in 'TS':
        for i in range(6):
            want = [L[side+'FiltX'], L['FiltY'] + i*L['FiltPitch'], L['FiltW'], L['FiltH']]
            parts = [find(root, f'{side}F{i}' + s) for s in ('', 'Low', 'Cut')]
            if all(p is not None for p in parts):
                # a chamfered button (owner fix 18:12x): top strip + lower body + corner fill the rectangle
                r = [[num(t, k) for k in ('x', 'y', 'width', 'height')] for t in parts]
                x0, y0 = min(q[0] for q in r), r[0][1]
                x1 = max(q[0] + q[2] for q in r)
                got = [x0, y0, x1 - x0, r[0][3] + r[1][3]]
                if got != want or r[2][1] != y0:
                    errors.append(f'{xml_path.name}: {side}F{i} + Low + Cut cover {got}, the layout says {want}')
            else:
                at(f'{side}F{i}', *want)
    return errors


def main():
    here = Path(__file__).resolve().parent
    if len(sys.argv) > 1:
        folder = Path(sys.argv[1])
        files = {k: (folder / f'Frame_{k}.xml', folder / f'Style_{k}.ini') for k in 'AC'}
        icon_dirs = [folder / 'icons_src', here / 'icons_src']
    else:
        bank = here.parents[1] / 'bank'
        files = {k: (bank / f'menus/prefabs/BANK/Frame_{k}.xml', bank / f'Config/FORESKIN/Addons/BANK/Style_{k}.ini')
                 for k in 'AC'}
        icon_dirs = [bank / 'textures/FORESKIN/Addons/BANK/icons', here / 'icons_src']
    grid_kids = runtime_kids(here.parents[1] / 'bank/NVSE/user_defined_functions/BANK/Grid.gek')
    if len(sys.argv) <= 1 and not grid_kids:
        print('Grid.gek: no runtime slot found - the check of the cells against it cannot run')
        sys.exit(1)
    icons = None
    for d in icon_dirs:
        if d.is_dir():
            icons = (icons or set()) | {p.stem for p in d.iterdir() if p.suffix.lower() in ('.dds', '.png')}
    bad = 0
    for key, (xml_path, ini_path) in files.items():
        if not xml_path.exists() or not ini_path.exists():
            print(f'style {key}: {xml_path.name} / {ini_path.name} not found - run gen_frame.py first')
            bad += 1
            continue
        errors = check_style(key, xml_path, ini_path, icons, grid_kids)
        if errors:
            bad += 1
            print(f'style {key}: {len(errors)} problem(s)')
            for e in errors[:60]:
                print('  - ' + e)
        else:
            print(f'style {key}: ok ({xml_path.stat().st_size // 1024} KB)')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
