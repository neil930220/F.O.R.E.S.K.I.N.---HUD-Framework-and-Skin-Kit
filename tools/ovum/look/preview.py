#!/usr/bin/env python3
r"""O.V.U.M. offline preview: the whole panel as the game draws it, to a PNG - no game needed.

usage:
  python3 preview.py [LOOK_FILE ...] [--page overall|gear|health|skills|tasks|map|all] [--out DIR] [--sub 0|1|2] [--hover 0|1|2] [--tab-hover 0..5]
                     [--snapshot FILE] [--page-snapshot FILE] [--player FILE] [--glass FILE] [--crop X,Y,W,H]
                     [--zoom N] [--watch]

--page gear / health / skills / tasks / map draws that page into out/render_<page>.png, --page all draws every page. Their values (GEAR:
worn slots, the item grid, pouches, card, stats; HEALTH: HP / AP, limbs, needs, effects): --page-snapshot FILE, else
<page>_snapshot.ini next to this script, else the game's Config\FORESKIN\Addons\OVUM\<page>_snapshot.ini
(addon.ini Snapshot=1 writes it when the page shows), else a built-in sample. Item / effect pictures the folder does
not have (the game's interface\icons) are drawn as grey stand-ins; the HEALTH figure (B.O.N.E.R. pictures) only
where the game's files are found, else the look's plain boxes.

It runs make.py (every look file: panel_A.py = the frame, overall_A.py = the page), then plays the game's own build
scripts (Build.gek + the generated PnLook*.gek for the frame and tabs, OvBuild.gek + OvLook*.gek for the page) with
gekplay, fills in the values the game writes, and draws every tile with the game's bitmap fonts and textures
(fnvdraw = B.A.N.K.'s renderer). Output: out/render_overall.png (2560 x 1440, Bald's screen) - with --crop also
render_overall_crop.png (x, y, w, h in screen pixels, --zoom times).

Values (names, numbers, rows): --snapshot FILE, else snapshot.ini next to this script, else the game's
Config\FORESKIN\Addons\OVUM\overall_snapshot.ini (addon.ini Snapshot=1 writes it), else a built-in sample.
Player picture: --player FILE (PNG / TGA), else player_shot.tga|png next to this script or in preview_assets/, else
the game's Config\FORESKIN\Addons\OVUM\player_shot.tga (addon.ini PreviewDump=1 saves it), else a grey stand-in.
Frosted glass (panel Gl): --glass FILE, else glass_shot.tga|png next to this script or in preview_assets/, else the
game's Config\FORESKIN\Addons\OVUM\glass_shot.tga (PreviewDump=1 saves it: the real blurred picture), else the
picture behind the panel blurred here the way OVUM.dll does it (quarter size, then _glr halvings and back up).
--watch draws again whenever a look file or art/ changes.
"""
import argparse, configparser, io, os, re, sys, time
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True   # no __pycache__ in the hand-off folder
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402
import fnvdraw  # noqa: E402
FNV = getattr(fnvdraw, '_mod', fnvdraw)   # the renderer module itself (its globals: TEXT_TOP, TEXSIZE)
import gekplay  # noqa: E402
import lookenv  # noqa: E402
import make  # noqa: E402
import preview_bench
import preview_views  # noqa: E402
from preview_views import VIEWS  # noqa: E402

SCREEN = (2560, 1440)
PX = SCREEN[1] / 960.0
SCREEN_UNITS_W = SCREEN[0] / PX
OVUM = 'HUDMainMenu/HSF_Root/OVUM'
FONTS_X = {27: 'textures/fonts/FORESKIN_Bender.fnt', 28: 'textures/fonts/FORESKIN_Bender_Bold.fnt'}
# text placement for fonts the B.A.N.K. calibration does not cover: font px from the tile's y to the line top.
# None = fnvdraw's default (-0.41 x line height). 27 / 28 (Bender): from the 0.14 OVERALL shot rule "capitals centred
# at y + 0.05 x zoom" (OvBuild.gek) - to be checked against a fresh in-game shot (README: CALIBRATION).
TEXT_TOP = {27: -6.5, 28: -7.0, 3: None}


def _load_texture_tga(raw, _dds=FNV.load_texture):
    """the B.A.N.K. loader reads DDS / .tex only; the game also shows .tga pictures (challenge icons of icon mods)"""
    if raw[:4] != b'DDS ' and len(raw) > 18 and raw[2] in (2, 10) and raw[16] in (24, 32):
        import io
        import numpy as np
        from PIL import Image
        return np.asarray(Image.open(io.BytesIO(raw)).convert('RGBA'), np.float32) / 255.0
    return _dds(raw)


FNV.load_texture = _load_texture_tga
fnvdraw.load_texture = _load_texture_tga

SAMPLE = {
    'BaV': '24', 'Nm': 'Courier', 'Kt': 'GOOD', 'Kv': '312', 'Xv': '9,450', 'Xn': '1,350 XP TO LEVEL 25',
    'Ke': 'FORESKIN\\Addons\\OVUM\\karma_3.dds', 'Xp': '0.42', 'sub': '0',
    'Mn0': '46', 'Mn1': '37', 'Mn2': '212', 'Mn3': '61', 'Mn4': '18', 'Mn5': '312',
}
_tiles = [('Q', 'QUESTS DONE', '46', 11194940), ('L', 'LOCATIONS', '212', 7319776), ('C', 'CHALLENGES', '18', 14729312),
          ('D', 'DAYS PASSED', '37', 12830898), ('Z', 'TIMES SLEPT', '29', 10522336), ('B', 'BOOKS READ', '11', 7319776),
          ('S', 'SPEECH WINS', '27', 11194940), ('$', 'CAPS TRADED', '18,406', 14729312),
          ('K', 'LOCKS PICKED', '34', 12830898), ('H', 'TERMINALS HACKED', '22', 7319776),
          ('P', 'POCKETS PICKED', '3', 14721082), ('?', 'STRANGER VISITS', '1', 9804932),
          ('W', 'CARAVAN WON', '5', 11194940), ('X', 'SPEECH FAILS', '9', 14047818)]
for _i, (_c, _l, _v, _rgb) in enumerate(_tiles):
    SAMPLE['M%d/Ic' % _i], SAMPLE['M%d/L' % _i], SAMPLE['M%d/V' % _i] = _c, _l, _v
    SAMPLE['M%d/I' % _i] = '%d,%d,%d' % (_rgb >> 16, (_rgb >> 8) & 255, _rgb & 255)
_rows = [('Common stats', '', 1), ('Level', '24', 0), ('Karma', 'GOOD    312', 0), ('Days passed', '37', 0),
         ('Date and time', 'Oct 31, 2281    14:05', 0), ('Location', 'Novac', 0), ('Tracked quest', 'Come Fly With Me', 0),
         ('Objective', 'Talk to Jason Bright', 0), ('Next level', '1,350 XP', 0),
         ('Health and physical condition', 'HP 285 / 300', 1), ('Action points', '82 / 90', 0),
         ('Damage threshold', '14', 0), ('Hunger', '120    minor', 0), ('Dehydration', '40    fine', 0),
         ('Sleep deprivation', '310    minor', 0), ('Radiation', '85    fine', 0), ('Crippled limbs', 'none', 0),
         ('Reputation', '', 1), ('NCR', 'Liked', 0), ('Caesar\'s Legion', 'Vilified', 0), ('Novac', 'Idolized', 0),
         ('Goodsprings', 'Accepted', 0), ('Powder Gangers', 'Hated', 0), ('Boomers', 'Neutral', 0),
         ('The Kings', 'Smiling Troublemaker', 0), (' ', ' ', 0), (' ', ' ', 0), (' ', ' ', 0), (' ', ' ', 0),
         ('Casino and Caravan', '', 1), ('Caravan games', '5 won / 2 lost', 0), ('Blackjack', '1,240 caps won', 0),
         ('Roulette', '300 caps won', 0), ('Slots', '75 caps won', 0)]
for _i, (_k, _v, _h) in enumerate(_rows):
    SAMPLE['R%d/K' % _i], SAMPLE['R%d/V' % _i], SAMPLE['R%d/hd' % _i] = _k, _v or ' ', str(_h)


CONTROL = __import__('re').compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')


def read_text(path):
    """a snapshot file without the control characters the game may leave in strings (0.29: five BEL bytes before an
    ammo name in gear_snapshot.ini - XML cannot hold them and the preview stopped)"""
    return CONTROL.sub('', open(path, encoding='cp1252', errors='replace').read())


def read_values(path):
    if not path:
        return dict(SAMPLE), 'built-in sample values'
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    cp.read_string(read_text(path))
    v = dict(cp.items('Overall')) if cp.has_section('Overall') else {}
    return v, 'values from ' + path


def find_first(*cands):
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return None


def game_file(assets, rel):
    """a file the game wrote (MO2 overwrite first)"""
    for m in assets._game_mods():
        p = lookenv.ci_path(m, rel)
        if p:
            return p
    return None


def build_tree(env, page='overall'):
    """the panel, OVERALL and the shown page, built by the game's own scripts"""
    exist = ['textures\\fonts\\FORESKIN_Bender.fnt', 'nvse\\plugins\\xfonts\\FORESKIN_EFT.txt',
             'textures\\fonts\\FORESKIN_Bender_Bold.fnt']
    pl = gekplay.Player(env.udf_dirs, env.ini_dirs, exists=exist)
    pl.run('OVUM\\Build.gek')
    pl.run('OVUM\\OvBuild.gek')
    if page in PAGE_PV:
        pl.run('OVUM\\' + PAGE_PV[page]['build'])
    if page in VIEWS:       # 0.57: the views of DATA / OVERALL
        if VIEWS.index(page) < 3:
            pl.run('OVUM\\DtBuild.gek')
        pl.run('OVUM\\SubBuild.gek', (VIEWS.index(page),))
    return pl


TAB_HOVER = [None]
BTN_HOVER = [None]     # 0.57: --button-hover 0 / 1 = the cursor on STOCK PIP-BOY (B0) / CLOSE (B1)


def text_lines(f, s, wrap):
    """the lines the game makes of a text (fnvdraw.Canvas.text breaks it the same way); wrap in font pixels, 0 = none"""
    out = []
    for para in s.split('\n'):
        cur = ''
        for word in para.split(' ') if wrap else ():
            t = (cur + ' ' + word) if cur else word
            if cur and f.width(t) > wrap:
                out.append(cur)
                cur = word
            else:
                cur = t
        out.append(cur if wrap else para)
    return out


def put_trait(t, tr, val):
    el = ET.Element(tr)
    el.text = '%g' % val
    t.traits[tr] = el


def apply_state(pl, vals, sub, hover, page='overall', gear=None, cv=None):     # cv: the views' size(picture), wide(text tile, words)
    ui = pl.ui
    def setv(path, value):
        t, el = ui.trait_el(OVUM + '/' + path, create=True)
        if el is None:
            return
        for c in list(el):
            el.remove(c)
        el.text = str(value)
    w = float(ui.trait_el(OVUM + '/_w')[1].text)
    h = float(ui.trait_el(OVUM + '/_h')[1].text)
    setv('_on', 1)
    px, py = int((SCREEN_UNITS_W - w) // 2), int((960 - h) // 2)
    setv('P/_sx', -px)          # Open.gek: the screen's left edge and width in panel units (the edge-to-edge pieces)
    setv('P/_sw', SCREEN_UNITS_W)
    setv('P/x', px)
    setv('P/y', py)
    for n in ('Dim', 'Gl', 'Pl'):   # Open.gek: the whole screen (0.46: the plate Pl too)
        if ui.tile(OVUM + '/P/' + n) is not None:
            setv('P/%s/x' % n, -px)
            setv('P/%s/y' % n, -py)
            setv('P/%s/width' % n, SCREEN_UNITS_W)
            setv('P/%s/height' % n, 960)
    setv('P/_glok', 1)
    for i in range(7):
        setv('P/T%d/_act' % i, 1 if i == PAGE_TAB[page] else 0)
        setv('P/T%d/_hov' % i, 1 if i == TAB_HOVER[0] else 0)   # --tab-hover: the cursor on page tab T<i>
    for i in range(2):
        setv('P/B%d/_hov' % i, 1 if i == BTN_HOVER[0] else 0)
    setv('P/N/string', '%s    LEVEL %s' % (vals.get('Nm', 'Courier'), vals.get('BaV', '1')))
    setv('P/C/string', ' ')
    if page in VIEWS[:3]:
        # DATA: the rail, one view
        setv('P/O/_on', 0)
        setv('P/D/_on', 1)
        setv('P/D/_sub', VIEWS.index(page))
        for i in range(3):
            setv('P/D/Ds%d/_act' % i, int(i == VIEWS.index(page)))
            setv('P/D/Ds%d/_hov' % i, int(hover == i and i != VIEWS.index(page)))
        preview_views.fill(ui, setv, page, gear, *cv)
        return
    if page in PAGE_PV:
        pv = PAGE_PV[page]
        setv('P/O/_on', 0)
        setv('P/%s/_on' % pv['root'], 1)
        pv['apply'](ui, setv, gear or {})
        return
    setv('P/O/_on', 1)
    setv('P/O/_pvon', 1)
    for k in ('Pt', 'BaV', 'Nm', 'Kt', 'Kv', 'Xv', 'Xn'):
        s = vals.get(k, ' ') or ' '
        if k == 'Pt':
            s = ' '         # the status line is empty once the picture shows
        setv('P/O/%s/string' % k, s)
        if ui.tile(OVUM + '/P/O/%ss' % k) is not None:
            setv('P/O/%ss/string' % k, s)
    if vals.get('Ke'):      # (a snapshot from before the textures moved still names the old folder)
        setv('P/O/Ke/filename', vals['Ke'].replace('FORESKIN\\OVUM\\', 'FORESKIN\\Addons\\OVUM\\'))
    # 0.56: the level badge (a snapshot from before 0.56 has no Le: the one for its level)
    setv('P/O/Le/filename', vals.get('Le') or badge_file(vals.get('BaV', '1')))
    try:
        setv('P/O/Xp/_fr', float(vals.get('Xp', '0')))
    except ValueError:
        pass
    sub = int(vals.get('sub', '0') or 0) if sub is None else sub
    if page in VIEWS:       # 0.57: RECORDS / REPUTATION
        sub = VIEWS.index(page)
        preview_views.fill(ui, setv, page, gear, *cv)
    setv('P/O/_sub', sub)
    for i in range(5):
        setv('P/O/Ot%d/_act' % i, 1 if i == sub else 0)
        setv('P/O/Ot%d/_ina' % i, 0 if i == sub else 1)
        setv('P/O/Ot%d/_hov' % i, 1 if hover == i and i != sub else 0)
    for i in range(6):
        setv('P/O/Mn%d/V/string' % i, vals.get('Mn%d' % i, ' ') or ' ')
    for i in range(14):
        for k in ('Ic', 'V', 'L'):
            setv('P/O/M%d/%s/string' % (i, k), vals.get('M%d/%s' % (i, k), ' ') or ' ')
        rgb = (vals.get('M%d/I' % i) or '').split(',')
        if len(rgb) == 3:
            for c, v in zip(('red', 'green', 'blue'), rgb):
                setv('P/O/M%d/I/%s' % (i, c), v.strip())
    for i in range(34):
        hd = 1 if (vals.get('R%d/hd' % i, '0') or '0').strip() in ('1', '1.0') else 0
        setv('P/O/R%d/K/string' % i, vals.get('R%d/K' % i, ' ') or ' ')
        setv('P/O/R%d/V/string' % i, vals.get('R%d/V' % i, ' ') or ' ')
        setv('P/O/R%d/_hd' % i, hd)
        kx = ui.trait_el(OVUM + '/P/O/R%d/%s' % (i, '_kxh' if hd else '_kx'))[1]
        if kx is not None and kx.text and float(kx.text) >= 0:
            setv('P/O/R%d/K/x' % i, kx.text)


PAGE_TAB = {'gear': 0, 'health': 1, 'skills': 2, 'tasks': 3, 'map': 4, 'overall': 5, 'notes': 6, 'challenges': 6,
            'radio': 6, 'records': 5, 'reputation': 5}
STANDIN = 'interface\\icons\\ovum_preview_item.dds'
VIEW_STATE = [None]
BENCH = [None]
PIC_SHAPE = {}   # preview only: tile -> picture width : height
GEAR_STATE = ['menu']   # 0.41b: --gear-state, what the built-in GEAR sample shows open (menu / inspect / none)
KEY = re.compile(r'^[A-Za-z_][A-Za-z0-9_/]*=')
PW, PH = 1706, 960      # 0.46: the panel (Build.gek)


def read_page(path, page):
    """<page>_snapshot.ini (GearSnap.gek / HlSnap.gek): 'path/trait=value' lines; a line that is not a key goes on
    with the value before it (a text with a line break)"""
    if not path:
        return PAGE_PV[page]['sample'](), 'built-in %s sample' % page.upper()
    v, last = {}, None
    for ln in read_text(path).splitlines():
        if ln.startswith('[') or ln == '#':
            last = None
            continue
        if KEY.match(ln):
            k, val = ln.split('=', 1)
            v[k] = val
            last = k
        elif last:
            v[last] += '\n' + ln
    return v, '%s values from %s' % (page.upper(), path)


def sample_gear():
    """what GEAR shows for a mid-game character, for when there is no gear_snapshot.ini yet"""
    v = {'_gn': '14', '_gp': '0', '_gpn': '1', '_gc': '0', 'IvW/string': 'WEIGHT 142 / 250', 'IvC/string': 'CAPS 2318',
         'F0/_act': '1'}
    worn = ['Combat Helmet', 'Sunglasses', ' ', 'Combat Armor', 'Service Rifle', '10mm Pistol', 'Machete',
            'Hub Trader Backpack', 'Web Belt', 'Leather Gloves', 'Desert Scarf']
    for i, n in enumerate(worn):
        has = 1 if n.strip() else 0
        v['S%d/_has' % i], v['S%d/N/string' % i] = str(has), (n if has else '-')
        v['S%d/Q/string' % i] = '87%' if has else ' '
        v['S%d/_cw' % i] = '0.87' if has else '-1'
        v['S%d/I/filename' % i] = STANDIN if has else 'FORESKIN\\Prompt\\none.dds'
    # 0.40: the OTHER worn list (7 items, the look shows _rows of them, Ct = "1-4 / 7")
    other = ['Wrist Watch', 'Holster', 'Dog Tags', 'Knee Pads', 'Ear Ring', 'Bandana', 'Goggles']
    v.update({'Ow/_n': str(len(other)), 'Ow/_top': '0', 'Ow/Ct/string': '1-4 / %d' % len(other)})
    for i, n in enumerate(other[:4]):
        t = 'Ow/W%d/' % i
        v.update({t + '_has': '1', t + 'N/string': n, t + '_cw': '0.9', t + 'I/filename': STANDIN,
                  t + '_sel': '1' if i == 1 else '0'})
    # the grid: (cells wide, high, count, category 0..5, short name)
    items = [(5, 2, 1, 1, 'SRV RFL'), (2, 2, 1, 1, '10MM'), (3, 1, 1, 1, 'MACHETE'), (3, 3, 1, 2, 'CMB ARM'),
             (2, 2, 1, 2, 'HELMET'), (1, 1, 6, 3, 'STIM'), (1, 1, 3, 3, 'RAD-X'), (1, 1, 2, 3, 'NUKA'),
             (1, 1, 120, 4, '5.56'), (1, 1, 84, 4, '10MM'), (2, 1, 1, 5, 'TOOLS'), (1, 1, 14, 5, 'SCRAP'),
             (1, 2, 1, 5, 'BOTTLE'), (2, 2, 1, 2, 'BACKPACK')]
    cols, cs = 11, 56.0
    used, k = set(), 0
    tint = [(40, 42, 41, 200), (34, 36, 38, 215), (22, 38, 52, 200), (66, 40, 20, 200), (54, 50, 22, 200),
            (40, 42, 41, 200)]
    for w, h, n, cat, name in items:
        for cell in range(11 * 11):
            x, y = cell % cols, cell // cols
            if x + w > cols or y + h > 11:
                continue
            cells = {(x + a, y + b) for a in range(w) for b in range(h)}
            if cells & used:
                continue
            used |= cells
            t = 'Gi/C%d/' % k
            tw, th = w * cs - 1, h * cs - 1
            r, g, b, a = tint[cat]
            v.update({t + '_has': '1', t + 'x': str(x * cs + 1), t + '_ry': str(y * cs + 1), t + '_w': str(tw),
                      t + '_h': str(th), t + '_r': str(r), t + '_g': str(g), t + '_b': str(b), t + '_a': str(a),
                      t + 'K/string': name, t + 'N/string': str(n), t + '_cv': '1' if n > 1 else '0',
                      t + 'I/filename': STANDIN, t + 'I/x': '0', t + 'I/y': '0', t + 'I/width': str(tw),
                      t + 'I/height': str(th)})
            k += 1
            break
    # 0.41: a drag in progress (the HELMET from the grid over GLOVES, which takes it) and the right-click menu open -
    # placed from the look's own tiles in apply_gear (_drag = the item tile and the slot, _menu = the item tile)
    v.update({'_drag': '4 9', '_menu': '1', 'Gi/Dm/_on': '1', 'Dh/_on': '1', 'Dh/_ok': '1',
              'Dg/_on': '1', 'Dg/I/filename': STANDIN,
              'Mn/_on': '1' if GEAR_STATE[0] == 'menu' else '0', 'Mn/_n': '5', 'Cd/Kr/_has': '1', 'Cd/Km/_has': '1'})
    # 0.41b: B.A.N.K.'s item menu - a glyph a row, DROP hovered
    bk = 'FORESKIN\\Addons\\OVUM\\bank\\'
    # 0.59: REPAIR and MODS
    for i, (label, act, glyph) in enumerate((('EQUIP', 2, 'ctx_add'), ('DROP', 5, 'ctx_rm'), ('INSPECT', 9, 'ctx_info'),
                                             ('REPAIR', 10, 'be_wrench'), ('MODS', 11, 'be_mod'))):
        v.update({'Mn/R%d/_has' % i: '1', 'Mn/R%d/_act' % i: str(act), 'Mn/R%d/L/string' % i: label,
                  'Mn/R%d/LH/string' % i: label, 'Mn/R%d/_en' % i: '1', 'Mn/R%d/Ic/filename' % i: (bk if glyph[:3] == 'ctx' else bk[:-5]) + glyph + '.dds',
                  'Mn/R%d/_hov' % i: '1' if i == 3 else '0'})
    if GEAR_STATE[0] == 'inspect':
        # 0.41b: B.A.N.K.'s INSPECT window on the SERVICE RIFLE, placed as GearIsp.gek places it (7 rows, 4 + 3)
        v.update({'Dg/_on': '0', 'Dh/_on': '0', 'Gi/Dm/_on': '0'})
        rows = [('DAMAGE', '22', 'st_dmg'), ('DPS', '41', 'st_dps'), ('CONDITION', '87/100', 'st_cnd'),
                ('AMMO', '5.56mm Round', 'cat_ammo'), ('WEIGHT', '9.00', 'st_wg'), ('VALUE', '1250', 'cur'),
                ('VALUE / WEIGHT', '138.9', 'st_vw')]
        half = (len(rows) + 1) // 2
        h = 278 + 21 * half + 4
        desc = ('A reliable rifle issued to NCR troopers. It chambers the 5.56mm round and is easy to repair '
                'with parts from other service rifles.')
        h += 17 * ((len(desc) + 59) // 60) + 12 + 4
        v.update({'Isp/_on': '1', 'Isp/x': str((PW - 480) // 2), 'Isp/y': str((PH - h) // 2 - 20),
                  'Isp/_h': str(h), 'Isp/_ds': '1',
                  'Isp/N/string': 'Service Rifle', 'Isp/Pa/string': 'Weapons > Rifles', 'Isp/Wg/string': '9.00',
                  'Isp/I/filename': STANDIN, 'Isp/I/x': str(1 + (478 - 330) // 2), 'Isp/I/y': str(40 + (230 - 110) // 2),
                  'Isp/I/width': '330', 'Isp/I/height': '110', 'Isp/D/string': desc,
                  'Isp/DR/y': str(278 + 21 * half + 4), 'Isp/D/y': str(278 + 21 * half + 10)})
        for i in range(16):
            t = 'Isp/Rows/K%d/' % i
            if i < len(rows):
                lab, val, ic = rows[i]
                x, y = (8, 278 + 21 * i) if i < half else (243, 278 + 21 * (i - half))
                v.update({t + '_has': '1', t + 'x': str(x), t + 'y': str(y), t + 'L/string': lab, t + 'V/string': val,
                          t + 'Ic/filename': bk + ic + '.dds'})
            else:
                v[t + '_has'] = '0'
    pouch = {'A': [('5.56', 120), ('10MM', 84), ('.308', 22)], 'D': [('STIM', 6), ('RAD-X', 3), ('NUKA', 2)],
             'Q': [('STIM', 6), ('NUKA', 2)]}
    for g, its in pouch.items():
        for i, (name, n) in enumerate(its):
            v.update({'%s%d/_has' % (g, i): '1', '%s%d/K/string' % (g, i): name, '%s%d/N/string' % (g, i): str(n),
                      '%s%d/_cv' % (g, i): '1', '%s%d/I/filename' % (g, i): STANDIN})
    for i, (val, fr) in enumerate([('142 / 250', 0.57), ('285 / 300', 0.95), ('85', 0.09), ('40', 0.04),
                                   ('120', 0.12), ('310', 0.31)]):
        v['St%d/V/string' % i], v['St%d/_fr' % i] = val, str(fr)
    v.update({'Cd/_has': '1', 'Cd/_act': '1', 'Cd/Nm/string': 'SERVICE RIFLE', 'Cd/I/filename': STANDIN,
              'Cd/Inf/string': 'Standard-issue NCR rifle, 5.56mm. Reliable and easy to repair.',
              'Cd/Hk/string': 'E  EQUIP    R  DROP', 'Cd/K0/string': 'WEIGHT', 'Cd/V0/string': '8',
              'Cd/K1/string': 'VALUE', 'Cd/V1/string': '1,250', 'Cd/K2/string': 'CONDITION', 'Cd/V2/string': '87%',
              'Cd/K3/string': 'DAMAGE', 'Cd/V3/string': '22', 'Cd/Ab/L/string': 'UNEQUIP'})
    return v


GEOM = ('x', 'y', 'width', 'height', '_w', '_h')


def badge_file(level):
    """0.56: LvBadge.gek's picture for a level (a whole number, held 1 .. 50)"""
    try:
        n = int(float(level))
    except (TypeError, ValueError):
        n = 1
    return 'FORESKIN\\Addons\\OVUM\\level\\%d.dds' % max(1, min(50, n))


def apply_values(ui, setv, v, root, geom=lambda key: False):
    """snapshot values onto the built page: a trait of a tile that exists (gekplay's -999 = the game had no such
    trait). Places and sizes stay the look's own (a snapshot from an older layout must not move tiles back) except
    where geom(key) says the scripts set them."""
    G = OVUM + '/P/%s/' % root
    for k, val in v.items():
        tile, _, tr = k.rpartition('/')
        if tr == '' or val.strip() == '-999' or (tr in GEOM and not geom(k)):
            continue
        if ui.tile(G + tile if tile else OVUM + '/P/' + root) is None:
            continue
        setv('P/%s/%s' % (root, k), val if tr in ('string', 'filename') else (val.strip() or '0'))


def sample_health():
    """what HEALTH shows for a hurt mid-game character, for when there is no health_snapshot.ini yet"""
    v = {'_fig': '1', 'HpV/string': '212 / 300', 'ApV/string': '82 / 90', 'NdR/string': '0 - 1000',
         'EfR/string': '4 ACTIVE', 'EfN/string': ' ', 'Bs/L/string': 'STIMPAK   6', 'Bs/_has': '1',
         'Bd/L/string': "DOCTOR'S BAG   0", 'Bd/_has': '0'}
    for i, c in enumerate((100, 82, 55, 100, 100, 0)):
        st = 2 if c == 0 else (1 if c < 67 else 0)
        v.update({'L%d/_fr' % i: str(c / 100.0), 'L%d/V/string' % i: '%d%%' % c, 'L%d/_cr' % i: str(int(st == 2)),
                  'L%d/_hu' % i: str(int(st == 1))})
        for j in range(3):
            v['Q%d/_s%d' % (i, j)] = str(int(st == j))
    for i, (nm, val, stage, bad) in enumerate((('RADS', 85, 'fine', 0), ('H2O', 310, 'minor', 0),
                                               ('FOOD', 120, 'fine', 0), ('SLEEP', 520, 'advanced', 1))):
        v.update({'N%d/Nm/string' % i: nm, 'N%d/V/string' % i: str(val), 'N%d/St/string' % i: stage,
                  'N%d/_fr' % i: str(val / 1000.0), 'N%d/_bad' % i: str(bad)})
    # 0.42: the Pip-Boy's EFFECTS rows (Bald's list 12-20 20:01, sorted by name), what each does; the look shows as many
    # as it has rows (the scroll knob with them when there are more), the card of row 7 open (apply_health places both)
    rows = (('A Truly Happy Medium', 'BUFF', 0, ' ', 'HP +40, AP +40'),
            ('Adv. Dehydration', 'NEED', 3, ' ', 'PER -2, INT -2'),
            ('Adv. Starvation', 'NEED', 3, ' ', 'STR -2, END -2'),
            ('Avant Apocalypse', 'CHEM', 0, '3:12', 'STR +1, END +2, AP +25'),
            ('Buffout Withdrawal', 'WITHDRAWAL', 2, ' ', 'STR -1, END -1'),
            ('Crit. Sleep Dep.', 'NEED', 3, ' ', 'INT -2, END -1, AGL -3'),
            ('Hooded Phantom Gas Mask', 'GEAR', 0, ' ', 'CHR -1, AP -20, Sneak +5, Rad. Resis. +15  +1 more'),
            ('Insane', 'HARMFUL', 1, ' ', 'PER -2, CHR -1, DR +10'),
            ('Prone Bonus', 'BUFF', 0, ' ', 'Sneak +10, Crit. Chan. +5'),
            ('Raider Assassin Armor', 'GEAR', 0, ' ', 'Sneak +5, Fire Resis. +20, Crit. Chan. +5'),
            ('Scout Compass', 'GEAR', 0, ' ', 'Survival +5'),
            ('Strong Back', 'ABILITY', 0, ' ', 'Lbs. +36'),
            ('Stimpak', 'MEDICINE', 0, '0:06', 'HP +54'),
            ('Super Stimpak', 'MEDICINE', 1, '1:48', 'STR -1, AGL -1'),
            ('Well Rested', 'BUFF', 0, '7h', ' '),
            ('Whiskey', 'ALCOHOL', 0, '4:00', 'STR +1, CHR +1, INT -1'))
    v['EfR/string'] = '%d ACTIVE' % len(rows)
    v['_ecnt'] = str(len(rows))
    for i, (nm, kd, k, t, fx) in enumerate(rows):
        v.update({'E%d/_has' % i: '1', 'E%d/Nm/string' % i: nm, 'E%d/Kd/string' % i: kd, 'E%d/T/string' % i: t,
                  'E%d/Fx/string' % i: fx, 'E%d/Ic/filename' % i: STANDIN})
        for j in range(4):
            v['E%d/_k%d' % (i, j)] = str(int(j == k))
    card = ('Charisma -1', 'Action Points -20', 'Sneak +5', 'Rad Resistance +15', 'Perception +1')
    v.update({'Ed/_on': '1', 'Ed/_row': '6', 'Ed/_n': str(len(card)), 'Ed/_ds': '1',
              'Ed/_h': str(40 + 20 * len(card) + 12 + 36 + 10),
              'Ed/N/string': 'Hooded Phantom Gas Mask', 'Ed/K/string': 'GEAR',
              'Ed/D/string': 'Worn: filters the air you breathe. (sample description - most base effects have none)'})
    for i, line in enumerate(card):
        v.update({'Ed/L%d/string' % i: line, 'Ed/L%d/_has' % i: '1'})
    return v


FIGURE_DIRS = ('FORESKIN\\Addons\\OVUM\\figure\\%s\\', 'FORESKIN\\Skins\\EFT\\boner\\figure\\%s\\',
               'FORESKIN\\Addons\\BONER\\figure\\%s\\')


def apply_health(ui, setv, v, has_texture=None):
    """the values, then the figure the way HlBuild.gek puts it in - only where its pictures can be found here"""
    # 0.42: HlFxHov.gek places the effect card and HlFxIc.gek the scroll knob (0.46: here by the look's own rows)
    look = lambda key: float(ui.trait_el(OVUM + '/P/H/' + key)[1].text)
    y0, dy, n = look('E0/y'), look('E1/y') - look('E0/y'), 0
    while ui.tile(OVUM + '/P/H/E%d' % n) is not None:
        n += 1
    v = dict(v)
    try:
        v['Ed/y'] = '%g' % max(y0, min(y0 + dy * float(v.get('Ed/_row') or 0), y0 + dy * n - float(v.get('Ed/_h') or 0)))
        cnt = float(v.get('_ecnt') or (v.get('EfR/string') or '0').split()[0])
    except ValueError:
        cnt = 0
    if cnt > n:
        bar = look('Eb/height')
        v.update({'Eb/visible': '1', 'Ek/visible': '1', 'Ek/height': '%g' % max(24, bar * n / cnt), 'Ek/y': '%g' % look('Eb/y')})
    apply_values(ui, setv, {k: val for k, val in v.items() if k not in ('_fig', '_figure', '_ecnt')}, 'H',
                 geom=lambda key: key in ('Ed/y', 'Ed/_h', 'Ek/y', 'Ek/height'))
    if (v.get('_fig') or '0').strip() not in ('1', '1.0') or has_texture is None:
        return
    # 0.52: a snapshot line _figure=<name> picks the figure like addon.ini HealthFigure= does
    dirs = [d % (v.get('_figure') or 'EFT').strip() for d in FIGURE_DIRS]
    d = next((d for d in dirs if has_texture(d + 'limb_head.dds')), None)
    if d is None:
        return
    H = OVUM + '/P/H/'
    for i, part in enumerate(('head', 'torso', 'larm', 'rarm', 'lleg', 'rleg')):
        fw = ui.trait_el(H + 'Q%d/_fw' % i)[1]
        fh = ui.trait_el(H + 'Q%d/_fh' % i)[1]
        for j in range(3):
            pic = d + 'hurt_%s.dds' % part                # 0.52: a figure in three layers may bring its own hurt pictures
            if j != 1 or not has_texture(pic):
                pic = d + 'limb_%s.dds' % part
            for nm, val in (('filename', pic), ('x', 0), ('y', 0),
                            ('width', fw.text if fw is not None else 280), ('height', fh.text if fh is not None else 560)):
                setv('P/H/Q%d/P%d/%s' % (i, j, nm), val)
    if has_texture(d + 'gear.dds'):
        setv('P/H/Gear/filename', d + 'gear.dds')
        setv('P/H/_gear', 1)
        setv('P/H/Fl/filename', 'FORESKIN\\Prompt\\none.dds')
    else:
        setv('P/H/Fl/filename', d + 'limb_line.dds')
    setv('P/H/_fig', 1)


def repack(v, cols, rows):
    """0.46: the grid items of a snapshot (or the sample) packed again for the look's number of columns, the way
    GearList.gek packs them: each at the first free place, rows top down. A snapshot holds only the items that were in
    view: when the list was longer (_gn) they come again until the look's view is full."""
    cs = float(v.get('_cs') or 56)
    items = {}
    for k, val in v.items():
        m = re.match(r'Gi/C(\d+)/(.+)$', k)
        if m:
            items.setdefault(int(m.group(1)), {})[m.group(2)] = val
    order = [items[i] for i in sorted(items) if (items[i].get('_has') or '0').strip() in ('1', '1.0')]
    out = {k: val for k, val in v.items() if not k.startswith('Gi/C')}
    if not order:
        return out
    more = float(v.get('_gn') or 0) > len(order)
    used, n, missed, i = set(), 0, 0, 0
    while missed < len(order) and (more or i < len(order)) and n < cols * rows:
        it = order[i % len(order)]
        i += 1
        w, h = (max(1, int(round((float(it[t]) + 1) / cs))) for t in ('_w', '_h'))
        spot = next(((x, y) for y in range(rows - h + 1) for x in range(cols - w + 1)
                     if not any((x + a, y + b) in used for a in range(w) for b in range(h))), None)
        if spot is None:
            missed += 1
            continue
        missed = 0
        used |= {(spot[0] + a, spot[1] + b) for a in range(w) for b in range(h)}
        for tr, val in it.items():
            out['Gi/C%d/%s' % (n, tr)] = val
        out['Gi/C%d/x' % n], out['Gi/C%d/_ry' % n] = '%g' % (spot[0] * cs + 1), '%g' % (spot[1] * cs + 1)
        n += 1
    return out


def apply_gear(ui, setv, v):
    """the GEAR values onto the built page. The grid items keep their cells: places and sizes from the snapshot are
    scaled from its cell size to the look's (Gi _cs). Item pictures are fitted the way PicPut.gek does it roughly:
    slots and the card into their picture box _ix _iy _iw _ih, pouches over the tile (_hw), grid items over _w x _h."""
    G = OVUM + '/P/G/'
    look = lambda key: float(ui.trait_el(G + key)[1].text)
    if look('Gi/_cols') != float(v.get('_cols') or 11):
        v = repack(v, int(look('Gi/_cols')), int(look('Gi/_rows')) + 1)
    if v.get('_drag'):
        # the sample's drag: the item tile it comes from is dimmed, the slot under the cursor lit, the ghost on it
        item, slot = v['_drag'].split()
        for tr in ('x', '_ry', '_w', '_h'):
            v['Gi/Dm/' + tr] = v.get('Gi/C%s/%s' % (item, tr), '0')
        x, y, w, h = (look('S%s/%s' % (slot, tr)) for tr in ('x', 'y', '_hw', '_hh'))
        v.update({'Dh/x': '%g' % x, 'Dh/y': '%g' % y, 'Dh/_w': '%g' % w, 'Dh/_h': '%g' % h,
                  'Dg/x': '%g' % (x + 22), 'Dg/y': '%g' % (y + 40)})
    if v.get('_menu'):
        x, y = (float(v.get('Gi/C%s/%s' % (v['_menu'], tr), '0')) for tr in ('x', '_ry'))
        v.update({'Mn/x': '%g' % (look('Gi/x') + x + 30), 'Mn/y': '%g' % (look('Gi/y') + y + 40)})
    pics = {}
    if GEAR_STATE[0] in ('repair', 'mods', 'amount'):
        bv, pics = preview_bench.values(GEAR_STATE[0], BENCH[0])
        v = dict(v, **bv)
        v.update({'Isp/_on': '0', 'Mn/_on': '0', 'Dg/_on': '0', 'Dh/_on': '0', 'Gi/Dm/_on': '0'})
        # the SELECTED card's REPAIR / MODS keys as GearCard.gek sets them (a snapshot from before 0.59 has none):
        # REPAIR for a weapon / armour copy with health, MODS for a weapon with a mod slot - the .json's 'card' says
        v.update(preview_bench.card_keys(GEAR_STATE[0], BENCH[0], v))
    # 0.59: the amount window's knob and fill are placed by BnAmt.gek (x / width)
    apply_values(ui, setv, v, 'G', geom=lambda key: key.startswith('Qty/'))
    preview_bench.place(ui, setv, pics, G)
    cs = ui.trait_el(G + 'Gi/_cs')[1]
    cs_new = float(cs.text) if cs is not None and cs.text else 56.0
    try:
        k = cs_new / float(v.get('_cs') or cs_new)
    except ValueError:
        k = 1.0
    num = lambda key, d=0.0: float(v[key]) if key in v and v[key].strip() not in ('', '-999') else d
    # 0.33: tiles sit at _ry - Gi _gs (snapshots before 0.33 have y = their place in view, Gi _gs 0)
    for i in range(400):
        t = 'Gi/C%d/' % i
        if ui.tile(G + t[:-1]) is None:
            break
        if t + 'x' not in v:
            continue
        ry = num(t + '_ry') if (t + '_ry') in v else num(t + 'y')
        w, h = (num(t + '_w', 55) + 1) * k - 1, (num(t + '_h', 55) + 1) * k - 1
        for nm, val in (('x', (num(t + 'x') - 1) * k + 1), ('_ry', (ry - 1) * k + 1), ('_w', w), ('_h', h)):
            setv('P/G/' + t + nm, '%g' % val)
        for nm, val in (('x', 0), ('y', 0), ('width', '%g' % w), ('height', '%g' % h)):
            setv('P/G/%sI/%s' % (t, nm), val)
    for f in ('Sf', 'Hf'):
        t = 'Gi/%s/' % f
        if t + 'x' in v and ui.tile(G + t[:-1]) is not None:
            for nm in ('x', '_w', '_h'):
                setv('P/G/' + t + nm, '%g' % (num(t + nm) * k))
            ry = num(t + '_ry') if (t + '_ry') in v else num(t + 'y')
            setv('P/G/' + t + '_ry', '%g' % (ry * k))
    # 0.41b: the INSPECT window - its place, height, picture, rule / description and rows are the scripts'
    for k in [k for k in v if k.startswith('Isp/')]:
        tile, _, tr = k.rpartition('/')
        if tr in ('x', 'y', 'width', 'height', '_h') and ui.tile(G + tile) is not None and v[k].strip() not in ('', '-999'):
            setv('P/G/' + k, v[k])
    # 0.41: the drag / menu tiles are placed by the scripts (x y _w _h from the snapshot)
    for t in ('Dg', 'Dm', 'Dh', 'Mn', 'Gi/Dm'):
        if ui.tile(G + t) is None:
            continue
        for nm in ('x', 'y', '_w', '_h', '_ry'):
            if (t + '/' + nm) in v and v[t + '/' + nm].strip() not in ('', '-999'):
                setv('P/G/%s/%s' % (t, nm), v[t + '/' + nm])
    if 'Dg/I/filename' in v:
        gw, gh = ui.trait_el(G + 'Dg/_gw')[1], ui.trait_el(G + 'Dg/_gh')[1]
        if gw is not None and gh is not None:
            for nm, val in (('x', '4'), ('y', '4'), ('width', '%g' % (float(gw.text) - 8)),
                            ('height', '%g' % (float(gh.text) - 8))):
                setv('P/G/Dg/I/' + nm, val)
    for t in ['S%d' % i for i in range(11)] + ['Ow/W%d' % i for i in range(12)] + ['Cd']:
        if (t + '/I/filename') in v:
            box = [ui.trait_el(G + t + '/' + n)[1] for n in ('_ix', '_iy', '_iw', '_ih')]
            if all(b is not None and b.text for b in box):
                bx = [float(b.text) for b in box]
                sh = PIC_SHAPE.get(t)
                if sh:   # keep the picture's shape inside the box, as PicPut.gek does in the game
                    w = min(bx[2], bx[3] * sh); h = w / sh
                    bx = [bx[0] + (bx[2] - w) / 2, bx[1] + (bx[3] - h) / 2, w, h]
                for n, b in zip(('x', 'y', 'width', 'height'), bx):
                    setv('P/G/%s/I/%s' % (t, n), '%g' % b)
    for g, n in (('A', 7), ('D', 7), ('Q', 8)):
        for i in range(n):
            t = '%s%d' % (g, i)
            if (t + '/I/filename') in v:
                hw = ui.trait_el(G + t + '/_hw')[1]
                if hw is not None and hw.text:
                    for nm, val in (('x', 0), ('y', 0), ('width', hw.text), ('height', hw.text)):
                        setv('P/G/%s/I/%s' % (t, nm), val)


def sample_skills():
    """what SKILLS shows for a mid-game character (all three views filled), for when there is no
    skills_snapshot.ini yet - a snapshot fills only the view that was open, the rest stays from here"""
    v = {'XL/string': '12', 'XN/string': '13', 'XC/string': 'LEVEL 12    1250 XP', 'XR/string': '750 XP TO LEVEL 13',
         'XB/_fr': '0.62', 'Kn/string': 'GOLD = 100'}
    skills = (('Barter', 'BA', 'CHR', 34, 0), ('Energy Weapons', 'EW', 'PER', 21, 0), ('Explosives', 'EX', 'PER', 18, 0),
              ('Guns', 'GU', 'AGI', 100, 1), ('Lockpick', 'LP', 'PER', 55, 1), ('Medicine', 'ME', 'INT', 47, 0),
              ('Melee Weapons', 'MW', 'STR', 15, 0), ('Repair', 'RE', 'INT', 62, 1), ('Science', 'SC', 'INT', 40, 0),
              ('Sneak', 'SN', 'AGI', 38, 0), ('Speech', 'SP', 'CHR', 29, 0), ('Survival', 'SU', 'END', 33, 0),
              ('Unarmed', 'UN', 'END', 12, 0))
    # 0.45: K13 = Big Guns (shown only with Kv/_bg 1 - the game's JIP Big Guns switch; --bigguns 0 / 1 here)
    skills = skills + (('Big Guns', 'BG', 'END', 26, 0),)
    # 0.46: sources (base, gear, chem, other, penalty) - a few cards with each kind
    # 0.47 (STEP 4 samples): only base (Explosives), gear (EW), gear + chem = exactly 100 (Guns, maxed), chem
    # (Medicine), other (Repair), every source + a penalty (Science), parts over 100 capped (Lockpick 80 + 15 + 10),
    # a base of 100 (Speech: the source line falls back to the game's text), penalties (Barter, Unarmed)
    src = {0: (38, 0, 0, 0, 4), 1: (16, 5, 0, 0, 0), 3: (85, 10, 5, 0, 0), 4: (80, 15, 10, 0, 0), 5: (37, 0, 10, 0, 0),
           7: (20, 0, 0, 34, 0), 8: (26, 5, 10, 8, 3), 9: (64, 15, 0, 10, 0), 10: (100, 0, 0, 0, 0),
           11: (68, 0, 0, 15, 0), 12: (16, 0, 0, 0, 4), 13: (26, 0, 0, 0, 0)}
    for i, (nm, ab, gv, val, tag) in enumerate(skills):
        t = 'Kv/K%d/' % i
        b, g, c, o, p = src.get(i, (val, 0, 0, 0, 0))
        val = min(100, b + g + c + o - p)
        v.update({t + '_base': str(b), t + '_gear': str(g), t + '_chem': str(c), t + '_other': str(o),
                  t + '_pen': str(p), t + '_total': str(val), t + 'Src/Sb/string': 'Base %d' % b,
                  t + 'Src/Sg/string': '+%d' % g, t + 'Src/Sc/string': '+%d' % c, t + 'Src/So/string': '+%d' % o,
                  t + 'Src/Sp/string': '-%d' % p})
        v.update({t + 'N/string': nm, t + 'Ab/string': ab, t + 'Gv/string': gv, t + '_fr': str(val / 100.0),
                  t + '_mx': str(int(val >= 100)), t + '_tg': str(tag), t + 'Tg/string': 'TAG' if tag else ' ',
                  t + 'V/string': '%d / 100' % val})
    perks = (('Wild Wasteland', 'TRAIT'), ('Good Natured', 'TRAIT'), ('Intense Training', 'RANK 2'),
             ('Cherchez La Femme', 'RANK 1'), ('Rapid Reload', 'RANK 1'), ('Educated', 'RANK 1'),
             ('Gunslinger', 'RANK 1'), ('Toughness', 'RANK 1'), ('Comprehension', 'RANK 1'), ('Hunter', 'RANK 1'),
             ('Run n\' Gun', 'RANK 1'), ('Travel Light', 'RANK 1'), ('Commando', 'RANK 1'), ('Sniper', 'RANK 1'),
             ('Hand Loader', 'RANK 1'), ('Strong Back', 'RANK 1'), ('Silent Running', 'RANK 1'),
             ('Better Criticals', 'RANK 1'), ('Finesse', 'RANK 1'), ('Ninja', 'RANK 1'), ('Grim Reaper\'s Sprint', 'RANK 1'))
    # 0.47: 19 rows in the full-screen look (Pv _rows), 21 perks so the scroll bar shows
    rows = 19
    v['Pv/Ps/_on'] = '1'
    v['Pv/Ps/_th'] = str(max(24, 665 * rows // len(perks)))
    v['Pv/Ps/_ty'] = '0'
    for i in range(rows):
        t = 'Pv/P%d/' % i
        has = i < len(perks)
        v.update({t + '_has': str(int(has)), t + '_sel': str(int(i == 2)), t + 'N/string': perks[i][0] if has else ' ',
                  t + 'Kd/string': perks[i][1] if has else ' '})
    v.update({'Pv/Pg/string': '1 / 1', 'Pv/Pd/_has': '1', 'Pv/Pd/Nm/string': 'Intense Training',
              'Pv/Pd/Kd/string': 'PERK    RANK 2', 'Pv/Pd/Im/filename': STANDIN,
              'Pv/Pd/Ds/string': 'With the Intense Training perk, you can put a single point into any of your '
                                 'S.P.E.C.I.A.L. attributes.'})
    # 0.38: the breakdown, mixed bonuses and penalties, totals above 10, 15 and 20 (base, gear, chem, other, pen)
    # 0.38b: _base counts traits / implants (Agility 8 = 7 points + a +1 trait); _perk = base - permanent penalties
    # (Intelligence: 1 of its 3 is a trait's -1, so perk requirements see 7)
    special = (('Strength', 6, 2, 0, 0, 1), ('Perception', 7, 0, 5, 0, 0), ('Endurance', 9, 4, 6, 0, 2),
               ('Charisma', 3, 0, 0, 0, 0), ('Intelligence', 8, 0, 0, 1, 3), ('Agility', 8, 1, 2, 0, 0),
               ('Luck', 9, 0, 0, 13, 0))
    perkpen = {'Intelligence': 1}
    top = 10
    for i, (nm, base, gear, chem, other, pen) in enumerate(special):
        val = base + gear + chem + other - pen
        top = max(top, val, base + gear + chem + other)
        t = 'Sv/Q%d/' % i
        note = 'base %d' % base + ('  +%d' % (val - base) if val > base else '  -%d' % (base - val) if val < base else '')
        v.update({t + 'N/string': nm, t + 'V/string': str(val), t + '_fr': str(min(1.0, val / 10.0)),
                  t + 'Nt/string': note, t + '_base': str(base), t + '_gear': str(gear), t + '_chem': str(chem),
                  t + '_other': str(other), t + '_pen': str(pen), t + '_total': str(val),
                  t + '_perk': str(base - perkpen.get(nm, 0))})
    v['Sv/_scale'] = str(max(10, -(-top // 5) * 5))
    return v


BIGGUNS = None   # --bigguns 0 / 1 (0.45), else the snapshot's Kv/_bg
VAULT_BOY = 0    # --vault-boy 1 (0.60): F11 "Stat pictures" + "Perk pictures" = VaultBoy, as OVUM.dll vbicons.h does it
_VB = {}


def vb_load():
    """the MO2 profile's AVIF / PERK icons (vb_boxes.py), once"""
    import vb_boxes
    if not _VB:
        _, src, recs = vb_boxes.source()
        av, perk = {}, {}
        for key, (t, sub, fl) in recs.items():
            ic = vb_boxes.text(sub, b'ICON')
            if ic and t == b'AVIF':
                av[vb_boxes.text(sub, b'EDID').lower()] = ic
            elif ic and t == b'PERK':
                perk.setdefault(vb_boxes.text(sub, b'FULL').lower(), ic)
        _VB.update(src=src, av=av, perk=perk, box={})
    return _VB


def vault_boy(setv, vals):
    """0.60: what OVUM:Icons does with both options on - the game's icons of the MO2 profile (vb_boxes.py: AVIF / PERK
    ICON, the visible part measured from the file), each fitted into its Vb / Ic box (the look's _bx _by _bs)"""
    import skills_A as SA
    import vb_boxes
    vb_load()

    def box(path):
        k = path.lower()
        if k not in _VB['box']:
            b = None
            if 'textures\\' + k in _VB['src']:
                b = vb_boxes.measure(_VB['src'].read('textures\\' + k))
            _VB['box'][k] = b
        return _VB['box'][k]

    def place(tile, path, bx, by, bs, flag_tile, flag):
        b = box(path) if path else None
        setv(flag_tile + '/' + flag, int(b is not None))
        if b is None:
            return
        du, dv = b[2] - b[0], b[3] - b[1]
        k = bs / max(du, dv)
        setv(tile + '/filename', path)
        for nm, val in (('x', bx + (bs - du * k) / 2 - b[0] * k), ('y', by + (bs - dv * k) / 2 - b[1] * k),
                        ('width', k), ('height', k)):
            setv(tile + '/' + nm, '%.4f' % val)

    air = 7
    cards = ('barter', 'energyweapons', 'explosives', 'smallguns', 'lockpick', 'medicine', 'meleeweapons', 'repair',
             'science', 'sneak', 'speech', 'survival', 'unarmed', 'bigguns')
    for i, nm in enumerate(cards):
        t = 'P/S/Kv/K%d' % i
        place(t + '/Vb', _VB['av'].get('av' + nm), air, air, SA.PIC - 2 * air, t, '_vb')
    for i, nm in enumerate(('strength', 'perception', 'endurance', 'charisma', 'intelligence', 'agility', 'luck')):
        t = 'P/S/Sv/Q%d/Portrait' % i
        place(t + '/Vb', _VB['av'].get('av' + nm), air, air, SA.PIC - 2 * air, t, '_vb')
    iy = (SA.ROW_H - SA.ICON_BOX) / 2
    for i in range(SA.ROWS):
        t = 'P/S/Pv/P%d' % i
        nm = vals.get('Pv/P%d/N/string' % i, '').strip().lower()
        has = vals.get('Pv/P%d/_has' % i, '0').strip() == '1'
        place(t + '/Ic', _VB['perk'].get(nm) if has else None, SA.ICON_X0, iy, SA.ICON_BOX, t, '_ic')
    nm = vals.get('Pv/Pd/Nm/string', '').strip().lower()
    place('P/S/Pv/Pd/Vb', _VB['perk'].get(nm), 34, 126, 240, 'P/S/Pv/Pd', '_vb')


def apply_skills(ui, setv, v, sub=None):
    """the sample under the snapshot (a snapshot holds only the view that was open), then the sub-tab: --sub 0 / 1 / 2
    shows SKILLS / PERKS / S.P.E.C.I.A.L. (default: the snapshot's, else SKILLS)"""
    vals = sample_skills()
    vals.update(v)
    # 0.56: the badges (older snapshots: from XL / XN, MAX = the level's own)
    xl = vals.get('XL/string', '1')
    xn = vals.get('XN/string', '')
    vals.setdefault('XLBadge/filename', badge_file(xl))
    vals.setdefault('XNBadge/filename', badge_file(xl if xn.strip().upper() == 'MAX' else xn))
    # 0.60: the perk page's picture as SkPerk.gek sets it (GetTexturePath of the perk): the sample's stand-in -> the real
    # picture of that perk in the MO2 profile, also without --vault-boy; a snapshot's own path (e.g. a perk replacer's
    # "S6S Perks\Callous.dds") is read from the profile the same way (the game finds it there: it drew it)
    im = vals.get('Pv/Pd/Im/filename')
    try:
        vb = vb_load()
    except Exception:
        vb = None
    if vb and im == STANDIN:
        im = vb['perk'].get(vals.get('Pv/Pd/Nm/string', '').strip().lower()) or im
        vals['Pv/Pd/Im/filename'] = im
    if vb and im and im != STANDIN and 'textures\\' + im.lower() in vb['src']:
        if vb['box'].get(im.lower()) is None:             # (decoded by PIL like the --vault-boy pictures)
            import vb_boxes
            vb['box'][im.lower()] = vb_boxes.measure(vb['src'].read('textures\\' + im.lower()))
    apply_values(ui, setv, vals, 'S')
    # 0.45: the Big Guns card and the card places as SkFill.gek sets them (Pip-Boy order, K1..K12 one slot on)
    bg = BIGGUNS
    if bg is None:
        try:
            bg = int(float(vals.get('Kv/_bg', '0') or 0))
        except ValueError:
            bg = 0
    setv('P/S/Kv/_bg', bg)
    setv('P/S/Kv/K13/_on', bg)
    for i in range(14):
        slot = (1 if i == 13 else i + 1 if i >= 1 else 0) if bg == 1 else i
        setv('P/S/Kv/K%d/_col' % i, slot % 2)
        setv('P/S/Kv/K%d/_row' % i, slot // 2)
    if sub is None:
        try:
            sub = int(float(vals.get('_sub', '0') or 0))
        except ValueError:
            sub = 0
    setv('P/S/_sub', sub)
    if VAULT_BOY:
        vault_boy(setv, vals)
    for i, view in enumerate(('Kv', 'Pv', 'Sv')):
        setv('P/S/%s/_on' % view, int(i == sub))
        setv('P/S/Ks%d/_act' % i, int(i == sub))


def sample_tasks():
    """what TASKS shows mid-game (OPEN sub-tab, one quest picked), for when there is no tasks_snapshot.ini yet"""
    v = {'_sub': '0', 'Tn/string': '9 OPEN', 'Pg/string': '1 / 1', 'Nm/string': 'Ring-a-Ding-Ding!',
         'St/string': 'ACTIVE', 'Ol/string': 'OBJECTIVES    2 OPEN    3 DONE', 'Om/string': ' ',
         'Bt/_on': '1', 'Bt/_has': '1', 'Bt/L/string': 'TRACKED  -  UNTRACK'}
    # 0.54: the mini map (no map picture here: a snapshot's Tw/Tm/filename brings it)
    v.update({'Tw/_has': '1', 'Tw/_sz': '1190', 'Tw/_ox': '130', 'Tw/_oy': '-545', 'Tk/string': '1.4 KM  EAST',
              'Tp/string': 'NEAR  NOVAC', 'Tx/string': ' ', 'Tw/Ty/_has': '1', 'Tw/Ty/_x': '520', 'Tw/Ty/_y': '150', 'Tw/Ty/_rz': '-1.2',
              'Tw/Tg/_has': '1', 'Tw/Tg/_x': '930', 'Tw/Tg/_y': '206',
              'Tw/Tq0/_has': '1', 'Tw/Tq0/_x': '930', 'Tw/Tq0/_y': '206', 'Tw/Tq0/_main': '1'})
    for i in range(33):
        v.update({'Tw/Td%d/_has' % i: '1', 'Tw/Td%d/_x' % i: '%g' % (540 + i * 11.2), 'Tw/Td%d/_y' % i: '%g' % (152.7 + i * 1.53)})
    quests = (('Ring-a-Ding-Ding!', 'ACTIVE'), ('Ghost Town Gunfight', ' '), ('Back in the Saddle', ' '),
              ('They Went That-a-Way', ' '), ('Volare!', ' '), ('Come Fly With Me', ' '),
              ('Wang Dang Atomic Tango', ' '), ('Bleed Me Dry', ' '), ('Climb Ev\'ry Mountain', 'FAILED'))
    for i in range(20):
        has = i < len(quests)
        v.update({'R%d/_has' % i: str(int(has)), 'R%d/_sel' % i: str(int(i == 0)),
                  'R%d/N/string' % i: quests[i][0] if has else ' ', 'R%d/Mk/string' % i: quests[i][1] if has else ' '})
    objectives = (('Find Benny on the Strip.', 0),
                  ('Get revenge on Benny, or let him go - your choice, but the Chairmen will not wait for long.', 0),
                  ('Talk to the Chairmen at the Tops.', 1), ('Enter the Strip.', 1), ('Find a way into New Vegas.', 1))
    for i in range(10):
        has = i < len(objectives)
        v.update({'O%d/_has' % i: str(int(has)), 'O%d/_dn' % i: str(objectives[i][1] if has else 0),
                  'O%d/T/string' % i: objectives[i][0] if has else ' '})
    return v


def apply_tasks(ui, setv, v, sub=None):
    """the sample under the snapshot, then the sub-tab (--sub 0 OPEN / 1 COMPLETED only lights the tab)"""
    vals = sample_tasks()
    vals.update(v)
    apply_values(ui, setv, vals, 'K')
    if sub is None:
        try:
            sub = int(float(vals.get('_sub', '0') or 0))
        except ValueError:
            sub = 0
    setv('P/K/_sub', sub)
    for i in range(2):
        setv('P/K/Ts%d/_act' % i, int(i == sub))


def sample_map():
    """what MAP shows mid-game (zoom 2, a picked marker, the tracked quest), for when there is no map_snapshot.ini
    yet: no map picture (Mi stays its plain colour) and the markers as plain squares - the game's pictures come with
    a snapshot (its Mi / Mk filenames) where the game's files are found"""
    import math
    sz, cx, cy = 1650.0, 0.45, 0.52
    v = {'_ok': '1', '_sb': '1', '_kn': '40', 'Mw/_sz': '%g' % sz, 'Mw/_ox': '%g' % (330 - cx * sz),
         'Mw/_oy': '%g' % (330 - cy * sz), 'Mx/string': ' ', 'Wn/string': 'MOJAVE WASTELAND',
         'Lc/string': 'NEAR  GOODSPRINGS', 'Ct/string': 'PICKED  MARKER', 'Cn/string': 'Goodsprings',
         'Ck/string': 'SETTLEMENT', 'Cb/L/string': 'FAST TRAVEL',
         'Qh/string': 'TRACKED QUEST    -    2 ON THIS MAP', 'Qn/string': 'Ain\'t That a Kick in the Head',
         'Cc/string': 'ZOOM x2.0', 'Fv0/string': '40 / 187', 'Fv1/string': '17', 'Fv2/string': '14:32',
         'Fk2/string': 'TUE 19 OCT'}
    objectives = ('Talk to Sunny Smiles at the Prospector Saloon.', 'Follow Sunny Smiles.',
                  'Kill the geckos at the well.')
    for i in range(6):
        has = i < len(objectives)
        v.update({'Qo%d/_has' % i: str(int(has)), 'Qo%d/T/string' % i: objectives[i] if has else ' '})
    rz = 0.6
    v.update({'Mw/Pc/_fx': '0.43', 'Mw/Pc/_fy': '0.55', 'Mw/Pc/_has': '1', 'Mw/Pc/_rz': '%g' % -rz})
    for i, (fx, fy, own) in enumerate(((0.49, 0.47, 1), (0.37, 0.6, 0), (0.52, 0.58, 0))):
        v.update({'Mw/Qt%d/_fx' % i: str(fx), 'Mw/Qt%d/_fy' % i: str(fy), 'Mw/Qt%d/_has' % i: '1',
                  'Mw/Qt%d/_own' % i: str(own)})
    for i in range(3, 9):
        v['Mw/Qt%d/_has' % i] = '0'
    for i in range(40):     # spread over the shown part, the same every time
        fx = 0.27 + ((i * 37) % 41) / 41.0 * 0.36
        fy = 0.34 + ((i * 23) % 43) / 43.0 * 0.36
        v.update({'Mw/Mk%d/_fx' % i: '%.4f' % fx, 'Mw/Mk%d/_fy' % i: '%.4f' % fy, 'Mw/Mk%d/_has' % i: '1',
                  'Mw/Mk%d/_tr' % i: str(int(i % 5 < 2))})
    v.update({'Mw/Hs/_fx': v['Mw/Mk7/_fx'], 'Mw/Hs/_fy': v['Mw/Mk7/_fy'], 'Mw/Hs/_has': '1',
              'Mw/Hr/_fx': v['Mw/Mk12/_fx'], 'Mw/Hr/_fy': v['Mw/Mk12/_fy'], 'Mw/Hr/_has': '1'})
    return v


def sample_local(v):
    """0.30 --sub 1: the LOCAL map - 5 x 5 cell pictures Lt0..Lt24 (the game renders them: here plain squares in two
    greys, a dark strip where the fog of war is), the player in the middle cell, doors as markers"""
    v = dict(v)
    v.update({'_lm': '1', 'Mw/_lm': '1', 'Mw/_sz': '990', 'Mw/_ox': '-165', 'Mw/_oy': '-165', '_kn': '6',
              'Wn/string': 'MOJAVE WASTELAND', 'Z3/L/string': 'WORLD MAP', 'Cn/string': 'Prospector Saloon',
              'Ck/string': 'DOOR', 'Ct/string': 'PICKED  MARKER', '_sb': '0',
              'Cc/string': 'MARKERS 6    CAN TRAVEL 1    ZOOM x1.2'})
    over = 4352 / 20480.0
    for k in range(25):
        i, j = k % 5, k // 5
        v.update({'Mw/Lt%d/_fx' % k: '%g' % (i / 5.0), 'Mw/Lt%d/_fy' % k: '%g' % (j / 5.0 - 224 / 20480.0),
                  'Mw/Lt%d/_fw' % k: '%g' % over, 'Mw/Lt%d/_fh' % k: '%g' % over, 'Mw/Lt%d/_has' % k: '1'})
    v.update({'Mw/Pc/_fx': '0.52', 'Mw/Pc/_fy': '0.47'})
    for i in range(9):
        v['Mw/Qt%d/_has' % i] = '0'
    v.update({'Mw/Qt0/_fx': '0.61', 'Mw/Qt0/_fy': '0.4', 'Mw/Qt0/_has': '1', 'Mw/Qt0/_own': '0'})
    for i in range(40):
        v['Mw/Mk%d/_has' % i] = '0'
    for i, (fx, fy, tr) in enumerate(((0.45, 0.42, 0), (0.57, 0.52, 0), (0.39, 0.6, 0), (0.66, 0.35, 0),
                                      (0.5, 0.3, 1), (0.3, 0.45, 0))):
        v.update({'Mw/Mk%d/_fx' % i: str(fx), 'Mw/Mk%d/_fy' % i: str(fy), 'Mw/Mk%d/_has' % i: '1',
                  'Mw/Mk%d/_tr' % i: str(tr)})
    v.update({'Mw/Hs/_fx': '0.45', 'Mw/Hs/_fy': '0.42', 'Mw/Hs/_has': '1', 'Mw/Hr/_has': '0'})
    return v


def apply_map(ui, setv, v, sub=None):
    """a snapshot as it is (the markers it lists, nothing more), else the sample; --sub 1 = the LOCAL map sample over
    it (a snapshot taken on the local map, _lm 1, is drawn as it is: its Lt places, the cell pictures as plain squares)"""
    vals = v if v else sample_map()
    if sub == 1 and vals.get('_lm', '0') != '1':
        vals = sample_local(vals)
    # 0.46: the view belongs to the window it was made in (Mw/width; the samples and older snapshots: 660) - scaled to
    # the look's window
    side = ui.trait_el(OVUM + '/P/Map/Mw/width')[1]
    if side is not None and side.text:
        vals = dict(vals)
        k = float(side.text) / float(vals.get('Mw/width') or 660)
        for t in ('Mw/_sz', 'Mw/_ox', 'Mw/_oy'):
            if t in vals:
                vals[t] = '%g' % (float(vals[t]) * k)
    apply_values(ui, setv, vals, 'Map')


PAGE_PV = {
    'map': dict(root='Map', build='MpBuild.gek', snap='map_snapshot.ini', sample=sample_map, apply=apply_map),
    'tasks': dict(root='K', build='TkBuild.gek', snap='tasks_snapshot.ini', sample=sample_tasks, apply=apply_tasks),
    'skills': dict(root='S', build='SkBuild.gek', snap='skills_snapshot.ini', sample=sample_skills, apply=apply_skills),
    'gear': dict(root='G', build='GearBuild.gek', snap='gear_snapshot.ini', sample=sample_gear, apply=apply_gear),
    'health': dict(root='H', build='HlBuild.gek', snap='health_snapshot.ini', sample=sample_health, apply=apply_health),
}


def stand_in_item():
    """a grey box with a cross: an item picture the folder does not have"""
    im = Image.new('RGBA', (128, 128), (96, 100, 102, 150))
    d = ImageDraw.Draw(im)
    d.rectangle([2, 2, 125, 125], outline=(160, 166, 168, 220), width=3)
    d.line([8, 8, 119, 119], fill=(150, 156, 158, 160), width=3)
    d.line([8, 119, 119, 8], fill=(150, 156, 158, 160), width=3)
    return np.asarray(im, np.float32) / 255.0


def stand_in(w, h, cv):
    """a grey figure on the room picture, for when there is no player_shot yet"""
    bd = cv.texture('FORESKIN\\Addons\\OVUM\\backdrop.dds')
    if bd is not None:
        im = Image.fromarray((bd * 255).astype(np.uint8), 'RGBA').resize((w, h), Image.BILINEAR)
    else:
        im = Image.new('RGBA', (w, h), (30, 36, 40, 255))
    d = ImageDraw.Draw(im)
    cx, top, feet = w * 0.5, h * 0.05, h * 0.86
    H = feet - top
    g = (92, 96, 98, 255)
    d.ellipse([cx - H * 0.055, top, cx + H * 0.055, top + H * 0.13], fill=g)
    d.rounded_rectangle([cx - H * 0.13, top + H * 0.15, cx + H * 0.13, top + H * 0.52], radius=int(H * 0.04), fill=g)
    d.rectangle([cx - H * 0.11, top + H * 0.5, cx - H * 0.02, feet], fill=g)
    d.rectangle([cx + H * 0.02, top + H * 0.5, cx + H * 0.11, feet], fill=g)
    d.rectangle([cx - H * 0.2, top + H * 0.17, cx - H * 0.13, top + H * 0.5], fill=g)
    d.rectangle([cx + H * 0.13, top + H * 0.17, cx + H * 0.2, top + H * 0.5], fill=g)
    return np.asarray(im, np.float32) / 255.0


def glass_blur(img, levels):
    """the frosted glass as OVUM.dll makes it: the screen at a quarter size, halved `levels` times, then back up
    (each step a linear StretchRect); the tile then stretches it over the screen"""
    w, h = max(64, img.width // 4), max(36, img.height // 4)
    cur = img.resize((w, h), Image.BILINEAR)
    sizes = [(w, h)]
    for i in range(1, levels + 1):
        sizes.append((max(4, w >> i), max(4, h >> i)))
        cur = cur.resize(sizes[-1], Image.BILINEAR)
    for sz in reversed(sizes[:-1]):
        cur = cur.resize(sz, Image.BILINEAR)
    return cur


def render(look_paths=None, out=None, sub=None, hover=None, snapshot=None, player=None, glass=None, quiet=False,
           page='overall', page_snapshot=None):
    env = lookenv.Env(out)
    make.make_all(out, quiet=True, paths=look_paths)
    assets = fnvdraw.Assets(env.cache)
    get0 = assets.get
    def get(rel):
        p = env.find_data(rel)
        return open(p, 'rb').read() if p else get0(rel)
    assets.get = get
    snap = snapshot or find_first(os.path.join(HERE, 'snapshot.ini'))
    if not snap:
        g = game_file(assets, 'config/FORESKIN/Addons/OVUM/overall_snapshot.ini')
        if g:
            snap = g
    vals, vsrc = read_values(snap)
    gear = None
    if page in PAGE_PV:
        sn = PAGE_PV[page]['snap']
        gs = page_snapshot or find_first(os.path.join(HERE, sn), os.path.join(env.cache, sn))
        if not gs:
            gs = game_file(assets, 'config/FORESKIN/Addons/OVUM/' + sn)
        gear, vsrc = read_page(gs, page)
        if page == 'health':
            gear = dict(gear)
    if page in VIEWS:
        gear = preview_views.load(page_snapshot) if page_snapshot else preview_views.SAMPLE[page]
        if VIEW_STATE[0]:
            page, gear = preview_views.VARIANT[VIEW_STATE[0]]
        vsrc = page_snapshot or 'the views\' sample'
    def tex_size(fn):
        q = env.find_texture(fn) or find_first(os.path.join(env.cache, 'textures', *fn.lower().split('\\')))
        data = open(q, 'rb').read() if q else assets.get('textures/' + fn.replace('\\', '/'))
        if not data:
            return None
        t = fnvdraw.load_texture(data)
        return t.shape[1], t.shape[0]
    pl = build_tree(env, page)
    if page == 'health':
        def has_texture(fn):
            return bool(env.find_texture(fn) or assets.get('textures/' + fn.replace('\\', '/')))
        PAGE_PV['health']['apply'] = lambda ui, setv, v: apply_health(ui, setv, v, has_texture)
    if page == 'skills':
        PAGE_PV['skills']['apply'] = lambda ui, setv, v: apply_skills(ui, setv, v, sub)
    if page == 'tasks':
        PAGE_PV['tasks']['apply'] = lambda ui, setv, v: apply_tasks(ui, setv, v, sub)
    if page == 'map':
        PAGE_PV['map']['apply'] = lambda ui, setv, v: apply_map(ui, setv, v, sub)
    fonts = fnvdraw.Canvas(assets, 8, 8)
    fonts.font_rel.update(FONTS_X)
    def wide(t, words):
        val = lambda tr, d: float(next((c.text for c in t if c.tag == tr and c.text), d))
        f = fonts.font(int(val('font', 1)))
        return f.width(words) * val('zoom', 100) / 100.0 * FNV.TEXT_K if f is not None else 0.0
    apply_state(pl, vals, sub, hover, page, gear, (tex_size, wide))
    root = pl.ui.tile(OVUM)
    xml = ET.tostring(root, encoding='unicode')
    top = fnvdraw.parse(xml)

    cv = fnvdraw.Canvas(assets, *SCREEN)
    cv.font_rel.update(FONTS_X)
    for f, v in TEXT_TOP.items():
        if v is not None:
            FNV.TEXT_TOP[f] = v
    # our own pictures first (art/ built, then O.V.U.M.'s / FORESKIN's textures), then the game's
    tex0 = cv.texture
    stand_ins = set()
    def texture(fn):
        key = fn.lower()
        if key not in cv.tex:
            p = env.find_texture(fn) or find_first(os.path.join(env.cache, 'textures', *key.split('\\')))
            if p:
                try:
                    cv.tex[key] = fnvdraw.load_texture(open(p, 'rb').read())
                except Exception as e:
                    cv.missing.add('%s (%s)' % (fn, e))
                    cv.tex[key] = None
            else:
                t = None
                if _VB and 'textures\\' + key in _VB['src']:
                    # 0.60: the game's icons as vb_boxes.py resolves them (the MO2 profile's winning file; about 200
                    # are TGA pictures named .dds - the game reads either)
                    try:
                        im = Image.open(io.BytesIO(_VB['src'].read('textures\\' + key))).convert('RGBA')
                        t = cv.tex[key] = np.asarray(im, np.float32) / 255.0
                        cv.missing.discard(fn)
                    except Exception:
                        t = None
                if t is None:
                    t = tex0(fn)
                if t is None and (key.startswith(('interface\\icons', preview_views.SHOT)) or key == STANDIN):
                    cv.missing.discard(fn)
                    stand_ins.add(fn)
                    t = cv.tex[key] = stand_in_item()
                return t
        return cv.tex[key]
    cv.texture = texture
    # 0.60: the game's icons --vault-boy placed, decoded here (fnvdraw's TGA reader is not the game's)
    for key in list(_VB.get('box', {})):
        if _VB['box'][key] is not None:
            im = Image.open(io.BytesIO(_VB['src'].read('textures\\' + key))).convert('RGBA')
            cv.tex[key] = np.asarray(im, np.float32) / 255.0
    FNV.TEXSIZE[0] = lambda fn: (lambda t: (t.shape[1], t.shape[0]) if t is not None else None)(cv.texture(fn))

    # the game behind the panel
    bd = find_first(os.path.join(env.cache, 'backdrop.jpg'), os.path.join(HERE, 'backdrop.jpg'))
    if bd:
        b = Image.open(bd).convert('RGB').resize(SCREEN)
        cv.img[:] = np.asarray(b, np.float32) / 255.0
    else:
        y = np.linspace(0, 1, SCREEN[1])[:, None, None]
        cv.img[:] = (np.array([0.32, 0.30, 0.26]) * (1 - y) + np.array([0.16, 0.15, 0.13]) * y).astype(np.float32)

    # the frosted glass: the game picture before the HUD (OVUM.dll's dump, else the backdrop blurred like the DLL)
    gp = glass or find_first(os.path.join(HERE, 'glass_shot.png'), os.path.join(HERE, 'glass_shot.tga'),
                             os.path.join(env.cache, 'glass_shot.png'), os.path.join(env.cache, 'glass_shot.tga'))
    if not gp:
        gp = game_file(assets, 'config/FORESKIN/Addons/OVUM/glass_shot.tga')
    if gp:
        gimg = Image.open(gp).convert('RGB')
        gsrc = 'glass picture ' + gp
    else:
        gl = pl.ui.trait_el(OVUM + '/P/Gl/_glr')[1]
        lv = min(6, max(1, int(float(gl.text)))) if gl is not None and gl.text else 3
        base = Image.fromarray((np.clip(cv.img, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')
        gimg = glass_blur(base, lv)
        gsrc = 'glass blurred here (%d steps)' % lv
    cv.tex['__glass__'] = np.asarray(gimg.convert('RGBA'), np.float32) / 255.0

    # the player picture
    pp = player or find_first(os.path.join(HERE, 'player_shot.png'), os.path.join(HERE, 'player_shot.tga'),
                              os.path.join(env.cache, 'player_shot.png'), os.path.join(env.cache, 'player_shot.tga'))
    if not pp:
        pp = game_file(assets, 'config/FORESKIN/Addons/OVUM/player_shot.tga')
    pv = pl.ui.tile(OVUM + '/P/O/Pv')
    pw = float(pl.ui.trait_el(OVUM + '/P/O/Pv/width')[1].text or 0)
    ph = float(pl.ui.trait_el(OVUM + '/P/O/Pv/height')[1].text or 0)
    if pp:
        cv.tex['__player__'] = np.asarray(Image.open(pp).convert('RGBA'), np.float32) / 255.0
        psrc = 'player picture ' + pp
    else:
        cv.tex['__player__'] = stand_in(max(8, int(pw * PX)), max(8, int(ph * PX)), cv)
        psrc = 'no player picture yet (grey stand-in)'

    # clip windows (MAP's Mw): a tile inside one is cut to it
    blit0 = cv.blit
    clip = [None]
    def blit(rgba, X, Y):
        if clip[0] is None:
            return blit0(rgba, X, Y)
        cx0, cy0, cx1, cy1 = clip[0]
        h, w = rgba.shape[:2]
        x0, y0, x1, y1 = max(X, cx0), max(Y, cy0), min(X + w, cx1), min(Y + h, cy1)
        if x1 > x0 and y1 > y0:
            blit0(rgba[y0 - Y:y1 - Y, x0 - X:x1 - X], x0, y0)
    cv.blit = blit

    def clip_of(t):
        """the clip window around t as a pixel box, or None"""
        p = t.parent
        while p is not None and p.tag != 'root':
            if fnvdraw.num(fnvdraw.get(p, 'clipwindow', 0.0)) == 1:
                ax = ay = 0.0
                q = p
                while q is not None and q.tag != 'root':
                    ax += fnvdraw.num(fnvdraw.get(q, 'x', 0.0))
                    ay += fnvdraw.num(fnvdraw.get(q, 'y', 0.0))
                    q = q.parent
                w, h = fnvdraw.num(fnvdraw.get(p, 'width', 0.0)), fnvdraw.num(fnvdraw.get(p, 'height', 0.0))
                return (round(ax * PX), round(ay * PX), round((ax + w) * PX), round((ay + h) * PX))
            p = p.parent
        return None

    # 0.36b: a text tile's width trait is its rendered width in game (B.A.N.K. preview owner fix 18:32x); the GEAR
    # cap glyph Cu and IvW are placed by IvC's width, and the grid's K / N texts by their own
    def walk(t):
        yield t
        for k in t.kids:
            yield from walk(k)
    for t in walk(top):
        if t.tag == 'text' and 'width' not in t.traits:
            f = cv.font(int(fnvdraw.num(fnvdraw.get(t, 'font', 1.0))))
            st = str(fnvdraw.get(t, 'string', ''))
            if f is not None and st.strip():
                k = fnvdraw.num(fnvdraw.get(t, 'zoom', 100.0)) / 100.0 * FNV.TEXT_K
                wrap = fnvdraw.num(fnvdraw.get(t, 'wrapwidth', 0.0))
                lines = text_lines(f, st, wrap / k if wrap > 0 else 0)
                for tr, val in (('width', max(f.width(ln) for ln in lines) * k), ('height', len(lines) * f.line * k)):
                    if tr not in t.traits:
                        el = ET.Element(tr)
                        el.text = str(val)
                        t.traits[tr] = el
    for t in walk(top):
        t.memo.clear()
    if page in VIEWS:       # 0.57: what the game knows only once the words are laid out (a note's scroll bar)
        preview_views.settle({t.name: t for t in walk(top) if t.parent is not None and t.parent.name in ('Bw', 'Nt')},
                             lambda t, tr: fnvdraw.num(fnvdraw.get(t, tr, 0.0)), put_trait, page, gear)
        for t in walk(top):
            t.memo.clear()
    for depth, order, t, x, y in fnvdraw.collect(top):
        a = fnvdraw.num(fnvdraw.get(t, 'alpha', 255.0))
        clip[0] = clip_of(t)
        if clip[0] is not None and t.tag == 'image':
            # a picture much bigger than its window (the zoomed map): only the part in the window is scaled
            w, h = fnvdraw.num(fnvdraw.get(t, 'width', 0.0)), fnvdraw.num(fnvdraw.get(t, 'height', 0.0))
            fn = fnvdraw.get(t, 'filename', '')
            cx0, cy0, cx1, cy1 = [c / PX for c in clip[0]]
            if fn and w > 0 and h > 0 and fnvdraw.num(fnvdraw.get(t, 'zoom', -1.0)) < 0 and \
                    (x < cx0 or y < cy0 or x + w > cx1 or y + h > cy1):
                tx = cv.texture(fn)
                vx0, vy0, vx1, vy1 = max(x, cx0), max(y, cy0), min(x + w, cx1), min(y + h, cy1)
                if vx1 <= vx0 or vy1 <= vy0:
                    continue
                if tx is not None:
                    H0, W0 = tx.shape[:2]
                    u0, u1 = int((vx0 - x) / w * W0), min(W0, int(np.ceil((vx1 - x) / w * W0)))
                    v0, v1 = int((vy0 - y) / h * H0), min(H0, int(np.ceil((vy1 - y) / h * H0)))
                    u1, v1 = max(u1, u0 + 1), max(v1, v0 + 1)
                    key = '__cut%d__' % order
                    cv.tex[key] = tx[v0:v1, u0:u1]
                    # the cut is whole texture pixels: place it where those pixels lie (the clip cuts the rest)
                    x, y = x + u0 / W0 * w, y + v0 / H0 * h
                    w, h = (u1 - u0) / W0 * w, (v1 - v0) / H0 * h
                    fn = key
                else:
                    x, y, w, h = vx0, vy0, vx1 - vx0, vy1 - vy0
                cv.image(fn, x, y, w, h, fnvdraw.colour(t), a)
                continue
        if t.tag == 'image':
            fn = fnvdraw.get(t, 'filename', '')
            if t.name == 'Pv' and t.parent is not None and t.parent.name == 'O':
                fn = '__player__'
            elif t.name == 'Gl' and t.parent is not None and t.parent.name == 'P':
                fn = '__glass__'
            if not fn:
                continue
            turn = fnvdraw.num(fnvdraw.get(t, 'rotateangle', 0.0))
            if turn and cv.texture(fn) is not None:     # turned about its middle (radians, + = counter-clockwise)
                key = '__turn%d__' % order
                im = Image.fromarray((cv.texture(fn) * 255).astype(np.uint8), 'RGBA')
                cv.tex[key] = np.asarray(im.rotate(turn * 180 / np.pi, Image.BICUBIC), np.float32) / 255.0
                fn = key
            cv.image(fn, x, y, fnvdraw.num(fnvdraw.get(t, 'width', 0.0)), fnvdraw.num(fnvdraw.get(t, 'height', 0.0)),
                     fnvdraw.colour(t), a, fnvdraw.num(fnvdraw.get(t, 'zoom', -1.0)),
                     fnvdraw.num(fnvdraw.get(t, 'cropx', 0.0)), fnvdraw.num(fnvdraw.get(t, 'cropy', 0.0)))
        elif t.tag == 'text':
            s = fnvdraw.get(t, 'string', '')
            cv.text(str(s), fnvdraw.num(fnvdraw.get(t, 'font', 1.0)), x, y, fnvdraw.num(fnvdraw.get(t, 'zoom', 100.0)),
                    fnvdraw.num(fnvdraw.get(t, 'justify', 1.0)), fnvdraw.colour(t), a,
                    fnvdraw.num(fnvdraw.get(t, 'wrapwidth', 0.0)))
    img = Image.fromarray((np.clip(cv.img, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')
    os.makedirs(env.out, exist_ok=True)
    path = os.path.join(env.out, 'render_%s.png' % page)
    img.save(path)
    if not quiet:
        print('%s  (%s; %s; %s)' % (path, vsrc, psrc, gsrc))
        for m in sorted(cv.missing):
            print('  not found: ' + m)
        if stand_ins:
            print('  %d item picture(s) drawn as grey stand-ins (the game\'s icons are not in this folder)'
                  % len(stand_ins))
    return img, path, cv.missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('look', nargs='*', help='look files (default: %s)' % ', '.join(make.LOOKS))
    ap.add_argument('--out')
    ap.add_argument('--sub', type=int)
    ap.add_argument('--bigguns', type=int, choices=(0, 1), help='SKILLS: the Big Guns card off / on (0.45)')
    ap.add_argument('--hover', type=int)
    ap.add_argument('--tab-hover', type=int, help='script id of the page tab the cursor is on (T0..T5)')
    ap.add_argument('--button-hover', type=int, choices=(0, 1), help='the cursor on STOCK PIP-BOY (0) / CLOSE (1)')
    ap.add_argument('--snapshot')
    ap.add_argument('--page-snapshot', '--gear-snapshot', dest='page_snapshot')
    ap.add_argument('--vault-boy', type=int, choices=(0, 1), default=0,
                    help='SKILLS: the F11 options Stat / Perk pictures = VaultBoy (0.60, the game\'s icons of the MO2 profile)')
    ap.add_argument('--page', default='overall', choices=('overall', 'gear', 'health', 'skills', 'tasks', 'map') + VIEWS + ('all',))
    ap.add_argument('--view-state', choices=sorted(preview_views.VARIANT), help='0.57: another sample of a view')
    ap.add_argument('--player')
    ap.add_argument('--glass')
    ap.add_argument('--crop')
    ap.add_argument('--zoom', type=float, default=1.0)
    ap.add_argument('--watch', action='store_true')
    ap.add_argument('--gear-state', default='menu', choices=('menu', 'inspect', 'none', 'repair', 'mods', 'amount'),
                    help='the built-in GEAR sample: the right-click menu open, the INSPECT window open, or neither')
    ap.add_argument('--bench', help='0.59: a .json for the REPAIR / WEAPON MODS window')
    a = ap.parse_args()
    BENCH[0] = a.bench
    global BIGGUNS, VAULT_BOY
    BIGGUNS = a.bigguns
    VAULT_BOY = a.vault_boy
    TAB_HOVER[0] = a.tab_hover
    BTN_HOVER[0] = a.button_hover
    GEAR_STATE[0] = a.gear_state
    VIEW_STATE[0] = a.view_state

    def once():
        for page in (('overall', 'gear', 'health', 'skills', 'tasks', 'map') + VIEWS if a.page == 'all' else (a.page,)):
            one(page)

    def one(page):
        img, path, miss = render(a.look or None, a.out, a.sub, a.hover, a.snapshot, a.player, a.glass,
                                 page=page, page_snapshot=a.page_snapshot if a.page != 'all' else None)
        if a.crop:
            x, y, w, h = [int(v) for v in a.crop.split(',')]
            c = img.crop((x, y, x + w, y + h))
            if a.zoom != 1:
                c = c.resize((int(w * a.zoom), int(h * a.zoom)), Image.NEAREST)
            cp = os.path.splitext(path)[0] + '_crop.png'
            c.save(cp)
            print(cp)
    once()
    if a.watch:
        def stamp():
            fs = (a.look or make.look_files()) + [os.path.join(HERE, 'art', f) for f in (os.listdir(os.path.join(HERE, 'art'))
                                                                      if os.path.isdir(os.path.join(HERE, 'art')) else [])]
            return tuple(os.path.getmtime(f) for f in fs if os.path.isfile(f))
        last = stamp()
        print('watching %s and art/ (Ctrl+C stops)' % ', '.join(os.path.basename(f) for f in (a.look or make.look_files())))
        while True:
            time.sleep(0.5)
            s = stamp()
            if s != last:
                last = s
                try:
                    once()
                except Exception as e:
                    print('ERROR: %s' % e)


if __name__ == '__main__':
    main()
