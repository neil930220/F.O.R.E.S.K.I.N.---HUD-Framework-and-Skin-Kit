"""O.V.U.M. GEAR page - look A.  THIS IS THE LOOK FILE: ChatGPT owns it (layout, colours, fonts, pictures).

Run `python3 make.py` after editing (then `python3 check.py` and `python3 preview.py`). API: see looklib.py's top.
0.46: the page is the whole 16:9 screen, 1706 x 960 HUD units (960 = screen height), its tiles sit at 0, 0 in the panel
(top-level x / y = panel units). Free area x 24 .. 1682, y 52 .. 888: the tab strip is above it, the footer (y 900 ..
960, the panel look draws it) below; QUICK USE sits in the footer's middle, x 560 .. 1240 is free there.

CONTRACT (check.py enforces it) - the game's scripts write into these tiles, so keep their NAMES, KINDS and the listed
children / traits; position, size, colour, font, zoom, depth, pictures and anything else are yours. Click areas: every
clickable tile is a TOP-LEVEL rect (or Ab inside Cd) with plain-number x / y and _hw / _hh = the width / height of its
click area from its x / y (the game reads them; keep the drawing inside that box).
  S0..S6  rect  worn slots HEADWEAR EYEWEAR MASK OUTFIT WEAPON SIDEARM MELEE. Traits the scripts set: _hov (cursor on
                it) _sel (selected) _has (an item in it) _cw (condition 0..1, -1 = none). _hw _hh click area = the slot's
                size. _ix _iy _iw _ih = the box the item picture is fitted into. _nc (0.46, optional) = the letters of
                the item name that fit; without it the scripts cut the name to about _hw / 9.5 letters.
                Children: I image (the item picture, scripts set texture + size), L text (slot name, "KEY n"),
                N text (item name), Q text (ammo "name  12 / 240" on the weapon slot).
  S7..S10 rect  (0.40) worn extras BACKPACK RIG GLOVES NECK - the same traits and children as S0..S6.
  Ow      rect  (0.40) the OTHER worn list (worn apparel no slot shows): traits _n (items) _top (first shown, the
                wheel scrolls it) _rows (rows shown, 1..12) _ry (first row's y in Ow) _rh (row height) _hw (row
                width = click width) _nc (name letters). Children: Ct text (count "7" or "1-4 / 7"), and W0..W11
                rect rows at y = _ry + i * _rh with traits _has _hov _sel _cw _ix _iy _iw _ih, children I image,
                N text. Show "none" with visible = Ow _n == 0.
  Dg      rect  (0.41) the drag ghost: traits _on (visible from it), _gw _gh (the picture box, the cursor at its
                middle); child I image (the item picture, scripts set it). Scripts set x / y.
  Dm      rect  (0.41) dims the dragged slot / OTHER row: traits _on _w _h; scripts set x y _w _h. Gi/Dm the same
                for a grid item inside the grid window (x _ry _w _h _on, y = _ry - Gi _gs like the item tiles).
  Dh      rect  (0.41) the slot under a dragged item: traits _on _ok (1 takes it, 0 does not) _w _h; x y set.
  Mn      rect  (0.41, 0.41b B.A.N.K.'s item menu) the right-click menu: traits _on _n (rows shown) _rw (row width)
                _rh (row pitch) _in (the rows' inset from Mn's x / y); rows R0..R5 rect at y = _in + i * _rh (traits
                _has _hov _act _en (0 = shown dim, not clickable); children L text (EQUIP UNEQUIP USE LOAD DROP
                INSPECT), LH text (the same, the hovered look), Ic image (the row glyph, scripts set it)). Scripts set
                Mn x / y (at the cursor) - keep it a top-level rect with a high depth.
  Isp     rect  (0.41b) the INSPECT window (B.A.N.K.'s): traits _on _w (width = its click area) _h (height, scripts
                set it) _ds (a description shown). Children N text (name), Pa text (path), Wg text (weight), I image
                (the picture; scripts set it inside the picture area 1, 40, 478 x 230), Cls rect (the close X: trait
                _hov, its click area 16 x 16 at its x / y), Rows rect with K0..K15 rect (trait _has; children Ic image,
                L text, V text; scripts place them), DR image (rule over the description), D text (description;
                scripts set its y). Dragged by its top 20 units.
  Cd      rect  the card of the selected item: traits _has _act (it has an action button). _ix _iy _iw _ih = the
                picture box. Children: I image, Nm text (name), Inf text (description), Hk text (kind, top right),
                V0..V3 text (WEIGHT VALUE CONDITION COUNT values), Ab rect = the action button (_hov, _hw _hh,
                child L text EQUIP / UNEQUIP / USE; show it with visible='_act').
  IvW     text  inventory weight line "WEIGHT 142 / 250" (0.33: no page line, no PREV / NEXT - the grid scrolls)
  IvC     text  caps line "CAPS 2318" (0.36b: split from IvW so B.A.N.K.'s cap glyph can sit in front of it)
  F0..F5  rect  category buttons ALL WPN APP AID AMMO MISC: _hov _act, _hw _hh
  Gi      window the item grid (0.33: L.window - a clip window over the view): traits _cs (cell size, units) _cols
                _rows (the view is _cols x _rows cells of _cs from Gi's x / y), _gs (how far the long grid is scrolled,
                units - the game sets it). Every tile in Gi sits at y = its own _ry - Gi _gs (the game sets _ry).
                Children:
                Gg image      the grid picture under the items (_ry, the game sets it to the first row in view)
                C0..C194 rect item tiles - scripts set x, _ry, _w _h (size), _r _g _b _a (the category colour), _cv
                              (count shown), _has; visible=X('<copy src="me()" trait="_has"/>'). Children I image
                              (picture), K text (short name, top right: x from _w), N text (count, bottom right),
                              Mm image (1.0.0 rc2: the weapon-mod mark, bottom left; scripts set its texture).
                Sf Hf rect    the selection / cursor frames: scripts set x _ry _w _h _on; visible from own _on.
  Sb      rect  the grid's scroll bar (0.33): traits _on (keep visible=X('<copy src="me()" trait="_on"/>')), _hov,
                _ty _th (thumb top / height, the game sets them), _hw _hh = click area. Child Th image = the thumb.
  A0..A6  rect  AMMO pouch, D0..D6 AID pouch, Q0..Q7 QUICK USE (hotkeys 1-8): traits _has _hov _cv, _hw _hh (= the
                tile size, the picture fills it). Children I image, K text (short name), N text (count); Q also Ky
                text (the key digit, scripts write it). A also trait _ld (0.33: the ammo loaded now, scripts set it).
  St0..St5 rect footer stats WEIGHT HP RADS H2O FOOD SLEEP: trait _fr (0..1), child V text (value).
Names OVUM.dll looks up (Map OVUM OVPV HSF_Root) are not allowed for any tile.
"""
import bench_A
from looklib import Look, X

OV = 'FORESKIN\\Addons\\OVUM\\'
NONE = 'FORESKIN\\Prompt\\none.dds'
PAPER = (229, 231, 221)
SILVER = (205, 214, 215)
MUTED = (174, 184, 181)
SAGE = (200, 209, 159)
INK = (23, 28, 26)
HEADER = (4, 6, 9, 165)
RULE = (209, 217, 208, 45)
TRACK = (5, 7, 9, 210)
HAIR = 2 / 3
# 0.46 (Claude, Bald 12-22 "cover the whole screen with o.v.u.m"): three columns over the whole page - the slots 118
# instead of 96, the card and its picture taller, 13 x 14 cells of the grid in view instead of 11 x 11.
LEFT, MID, RIGHT = 24, 458, 882
TOP, BOTTOM, EDGE = 52, 888, 1682
EQ_W, MID_W, IV_W = 420, 410, EDGE - RIGHT
GRID_X, GRID_Y, CS, COLS, ROWS = 938, 98, 56, 13, 14
# 0.33: item tiles - one per item in view, the view plus the row scrolling in: 13 x 15 one-cell items at most
POOL = COLS * (ROWS + 1)

# The seven script indices stay in game order. The caption and the glass
# below it share one hit area. Leave unoccupied space around the figure.
CAP, SIDE = 17, 118
SX = tuple(LEFT + 18 + i * (SIDE + 15) for i in range(3))              # 42 175 308
SY = tuple(TOP + 10 + i * (CAP + SIDE + 10) for i in range(4))         # 62 207 352 497
GUN = 2 * SIDE + 15
SLOTS = (
    (SX[1], SY[0], SIDE, 'HEADWEAR', 'head'),
    (SX[0], SY[0], SIDE, 'EYEWEAR', 'eyes'),
    (SX[2], SY[0], SIDE, 'MASK', 'mask'),
    (SX[1], SY[1], SIDE, 'BODY ARMOR', 'armor'),
    (SX[0], SY[2], GUN, 'WEAPON', 'longgun'),
    (SX[2], SY[2], SIDE, 'SIDEARM', 'pistol'),
    (SX[2], SY[3], SIDE, 'MELEE', 'melee'),
    # 0.40 placeholder (Claude): S7..S10 worn extras in the free cells of the same grid - restyle freely.
    (SX[2], SY[1], SIDE, 'BACKPACK', 'pack'),
    (SX[0], SY[3], SIDE, 'RIG', 'rig'),
    (SX[0], SY[1], SIDE, 'GLOVES', 'gloves'),
    (SX[1], SY[3], SIDE, 'NECK', 'neck'),
)
# 0.40 placeholder (Claude): the OTHER worn list under the slots - plain dark rows.
# 0.41b: the right-click menu and the INSPECT window are B.A.N.K.'s (tools/bank/gen_frame.py CTX_* / ISP_*, style A
# colours) - copied so the default look matches it; restyle freely within the contract.
MENU_W, MENU_H, MENU_P = 160, 18, 19
ISP_W, ISP_TH, ISP_PY, ISP_PH, ISP_SY, ISP_ROWS = 480, 20, 40, 230, 278, 16
ISP_CW = (ISP_W - 2 - 3 * 8) // 2
BK = OV + 'bank\\'
CTX_GAP, CTX_BAR, CTX_CELL = (0x0A, 0x0B, 0x0B), (0x24, 0x26, 0x25), (0x1B, 0x1C, 0x1C)
CTX_HOT, CTX_INK, CTX_INK_HOT = (0x3E, 0x08, 0x06), (0xB4, 0xB6, 0xB5), (0xEA, 0xDA, 0xDA)
ISP_BG, ISP_TITLE, ISP_NAME, ISP_ICON = (0, 0, 0), (0x19, 0x1B, 0x1B), (0xD6, 0xD8, 0xD8), (0x9A, 0x9C, 0x9C)
ISP_X, ISP_X_HOT, ISP_X_INK = (0x41, 0x0C, 0x0C), (0x7A, 0x17, 0x12), (0xC8, 0xCA, 0xCA)
ISP_PATH, ISP_STRIPE, ISP_EDGE = (0x6E, 0x72, 0x72), (0x3C, 0x3E, 0x40), (0x4B, 0x4F, 0x52)
ISP_RULE, ISP_DESC = (0x19, 0x1B, 0x1B), (0xA8, 0xAA, 0xAA)
INF_ROW, INF_ICON, INF_LABEL, INF_INK = (0x11, 0x12, 0x12), (0xA8, 0xB0, 0xB4), (0xD2, 0xD2, 0xD2), (0xC8, 0xCA, 0xCA)


def rgb(c):
    return '<red>%d</red><green>%d</green><blue>%d</blue>' % c


def bank_y(centre):
    """B.A.N.K.'s mid_y: y for a font-2 46 % text whose visible middle sits on centre"""
    return round(centre - 0.08 * 46)
OW_X, OW_Y, OW_W, OW_ROWS, OW_RY, OW_RH = SX[0], 644, 3 * SIDE + 30, 8, 20, 20
FILTERS = (('ALL ITEMS', 'all'), ('WEAPONS', 'weapon'), ('APPAREL', 'apparel'),
           ('AID', 'aid'), ('AMMO', 'ammo'), ('MISC', 'misc'))
# Restrict the six readouts to the foot of the equipment glass.
STAT_Y = 837
STATS = (
    ('WEIGHT', 42, 92, 'gear_ico_weight', (173, 202, 180)),
    ('HP', 142, 84, 'sec_health', (192, 219, 115)),
    ('RADS', 234, 42, 'gear_ico_rad', (223, 182, 105)),
    ('H2O', 284, 42, 'gear_ico_water', (139, 204, 233)),
    ('FOOD', 334, 42, 'gear_ico_food', (222, 206, 148)),
    ('SLEEP', 384, 42, 'stat_sleep', (187, 188, 216)),
)


def art(name):
    return OV + 'gear_' + name + '.dds'


def parent(trait, ops=''):
    return X('<copy src="parent()" trait="%s"/>%s' % (trait, ops))


def heading(root, key, x, y, width, title, height=36):
    root.image(key + 'B', x, y, width, height, color=HEADER, depth=2)
    root.image(key + 'U', x, y + height - HAIR, width, HAIR, color=RULE, depth=3)
    root.text(key + 'T', x + 14, y + height / 2 - 3.5, title, font='B', color=PAPER, zoom=70)


def equipment(L):
    L.image('EqGlass', LEFT, TOP, EQ_W, BOTTOM - TOP, tex=art('dressing'), depth=1)
    # the figure keeps its 300 : 464 shape behind the four slot rows
    # 0.52 (Claude, Bald 12-28): the riot silhouette of HEALTH (healthfig.py); left, because its rifle reaches out that way
    L.image('Figure', LEFT + 1, SY[0], 368, 569, tex=art('wanderer'), color=(212, 207, 207, 54),
            depth=2)
    empty = parent('_has', '<eq>0</eq>')
    condition = parent('_cw', '<gt>-0.5</gt><and src="parent()" trait="_has"/>')
    height = CAP + SIDE
    for i, (x, y, w, name, symbol) in enumerate(SLOTS):
        gun = i == 4
        material = 'sling' if gun else 'worn'
        s = L.rect('S%d' % i, x, y, depth=6, _hov=0, _sel=0, _has=0, _cw=-1,
                   _hw=w, _hh=height, _ix=6, _iy=CAP + 23, _iw=w - 12, _ih=SIDE - 40, _nc=38 if gun else 17)
        s.image('Label', 0, 0, SIDE, CAP, tex=art('caption'), depth=1)
        s.text('L', 6, 6, name, font='B', color=SILVER, zoom=46 if i >= 4 else 48)
        s.image('Empty', 0, CAP, w, SIDE, tex=art('long_empty' if gun else 'empty'),
                color=(215, 217, 222, 214), depth=1, visible=empty)
        s.image('Body', 0, CAP, w, SIDE, tex=art(material), depth=1, visible='_has')
        # The weapon and the knife pictograms use a 3:1 canvas.
        iw = 200 if gun else (96 if i == 6 else 70)
        ih = iw / 3 if gun or i == 6 else iw
        s.image('Ghost', (w - iw) / 2, CAP + (SIDE - ih) / 2, iw, ih, tex=art('ico_' + symbol),
                color=(186, 195, 197, 59), visible=empty, depth=2)
        s.image('I', 0, 0, 1, 1, tex=NONE, depth=3, visible='_has')
        # The item name sits inside the top edge. The lower right is reserved
        # for status or ammunition. Both fields come from the game.
        s.text('N', w - 5, CAP + 5.5, font='B', justify=4, color=PAPER,
               zoom=48 if gun else 45, wrap=w - 8, visible='_has')
        s.text('Q', w - 6, height - 12.5, font='B', justify=4, color=(223, 226, 195),
               zoom=54 if gun else 48, visible='_has')
        # Measure condition along the right edge, away from the two text lines.
        span = SIDE - 42
        s.image('Track', w - 3.5, CAP + 23, 1.5, span, color=TRACK, depth=5, visible=condition)
        fill = parent('_cw', '<max>0</max><min>1</min><mul>%d</mul>' % span)
        top = parent('_cw', '<max>0</max><min>1</min><mul>-%d</mul><add>%d</add>' %
                     (span, CAP + 23 + span))
        s.image('Fill', w - 3.5, top, 1.5, fill, color=SAGE, depth=6, visible=condition)
        s.image('Hot', 0, CAP, w, SIDE, tex=art(material + '_line'), color=(224, 234, 239, 190),
                depth=7, visible='_hov')
        s.image('Sel', 0, CAP, w, SIDE, tex=art(material + '_line'), color=(228, 171, 74),
                depth=8, visible='_sel')


def others(L):
    o = L.rect('Ow', OW_X, OW_Y, depth=6, _n=0, _top=0, _rows=OW_ROWS, _ry=OW_RY, _rh=OW_RH, _hw=OW_W,
               _hh=OW_RY + OW_ROWS * OW_RH, _nc=44)
    o.image('Base', 0, 0, OW_W, OW_RY + OW_ROWS * OW_RH, color=(4, 7, 9, 137), depth=1)
    o.text('Tt', 7, 7, 'OTHER WORN', font='B', color=SILVER, zoom=48)
    o.text('Ct', OW_W - 7, 7, justify=4, color=MUTED, zoom=48)
    o.text('Nn', 9, OW_RY + 6, 'NONE', color=(174, 184, 181, 120), zoom=50,
           visible=parent('_n', '<eq>0</eq>'))
    for i in range(12):
        w = o.rect('W%d' % i, 0, OW_RY + i * OW_RH, depth=3, _has=0, _hov=0, _sel=0, _cw=-1,
                   _ix=4, _iy=1, _iw=OW_RH - 2, _ih=OW_RH - 2,
                   visible=X('<copy src="me()" trait="_has"/>'))
        w.image('Row', 2, 0, OW_W - 4, OW_RH - 1, color=(12, 16, 18, 150), depth=1)
        w.image('Hot', 2, 0, OW_W - 4, OW_RH - 1, color=(224, 234, 239, 40), depth=2, visible='_hov')
        w.image('Sel', 2, 0, OW_W - 4, OW_RH - 1, color=(228, 171, 74, 90), depth=3, visible='_sel')
        w.image('I', 0, 0, 1, 1, tex=NONE, depth=4, visible='_has')
        w.text('N', OW_RH + 8, 6, font='B', color=PAPER, zoom=47, visible='_has')


def dragging(L):
    # 0.41 placeholder (Claude): drag and drop + the right-click menu. Scripts set every x / y and the _on flags.
    on = X('<copy src="me()" trait="_on"/>')
    w, h = parent('_w'), parent('_h')
    # the dimmed source slot / OTHER row
    d = L.rect('Dm', LEFT, TOP, depth=40, visible=on, _on=0, _w=SIDE, _h=SIDE)
    d.image('B', 0, 0, w, h, color=(3, 5, 6, 170), depth=1)
    # the slot under a dragged item: green = it takes it, red = it does not (_ok)
    t = L.rect('Dh', LEFT, TOP, depth=41, visible=on, _on=0, _ok=0, _w=SIDE, _h=SIDE)
    ok = parent('_ok', '<eq>1</eq>')
    no = parent('_ok', '<eq>0</eq>')
    for key, colour, vis in (('G', (120, 200, 110), ok), ('R', (215, 80, 60), no)):
        t.image(key + 'f', 0, CAP, w, parent('_h', '<add>-%d</add>' % CAP), color=colour + (46,), depth=1, visible=vis)
        t.image(key + 't', 0, CAP, w, 2, color=colour, depth=2, visible=vis)
        t.image(key + 'b', 0, parent('_h', '<add>-2</add>'), w, 2, color=colour, depth=2, visible=vis)
        t.image(key + 'l', 0, CAP, 2, parent('_h', '<add>-%d</add>' % CAP), color=colour, depth=2, visible=vis)
        t.image(key + 'r', parent('_w', '<add>-2</add>'), CAP, 2, parent('_h', '<add>-%d</add>' % CAP),
                color=colour, depth=2, visible=vis)
    # the ghost: the item picture under the cursor, fitted into _gw x _gh
    g = L.rect('Dg', LEFT, TOP, depth=45, visible=on, _on=0, _gw=96, _gh=64)
    g.image('B', 0, 0, 96, 64, color=(8, 11, 12, 120), depth=1)
    g.image('I', 0, 0, 1, 1, tex=NONE, color=(255, 255, 255, 215), depth=2)
    # 0.41b (Bald 12-20 19:24 "click menu and inspect can see how bank do, just copy it"): the right-click menu is
    # B.A.N.K.'s item menu Ctx (tools/bank/gen_frame.py M9, style A) - a dark backing that shows as a 1-unit gap round
    # full-width bars 18 high at a 19 pitch, a glyph cell on the left, the name in caps (game font 2 at 46 %), the
    # hovered bar dark red with brighter text; a row that cannot be used is drawn at alpha 100.
    m = L.rect('Mn', 600, 300, depth=50, visible=on, _on=0, _n=0, _rw=MENU_W - 2, _rh=MENU_P, _in=1)
    m.image('Bg', 0, 0, MENU_W, parent('_n', '<mul>%d</mul><add>1</add>' % MENU_P), color=CTX_GAP + (235,), depth=1)
    bw = MENU_W - 2
    dim = X('<copy src="parent()" trait="_en"/><mul>155</mul><add>100</add>')
    row = m.repeat('R', 6, 1, 1, dy=MENU_P, depth=2, visible=X('<copy src="me()" trait="_has"/>'),
                   _has=0, _hov=0, _act=0, _en=1)
    row.image('B', 0, 0, bw, MENU_H, color=CTX_BAR + (235,), depth=1)
    row.image('Cell', 0, 0, MENU_H, MENU_H, color=CTX_CELL + (235,), depth=1.2)
    row.image('H', 0, 0, bw, MENU_H, color=CTX_HOT, depth=1.5, visible='_hov')
    row.image('Ic', 4, 4, MENU_H - 8, MENU_H - 8, tex=BK + 'ctx_info.dds', color=X(rgb(CTX_INK) + '<alpha>%s</alpha>' % dim),
              depth=2)
    row.text('L', MENU_H + 6, bank_y(MENU_H / 2 + 1), font=2, zoom=46, depth=2,
             color=X(rgb(CTX_INK) + '<alpha>%s</alpha>' % dim))
    row.text('LH', MENU_H + 6, bank_y(MENU_H / 2 + 1), font=2, zoom=46, depth=2.5, color=CTX_INK_HOT, visible='_hov')


def inspect(L):
    # 0.41b: the INSPECT window Isp = B.A.N.K.'s (gen_frame.py ISP_*, Isp.gek): 480 wide, a title bar (a glass glyph,
    # the name, a dark red X), the path ("Apparel > Headgear") and the weight, the picture centred on dark stripes, the
    # stat rows in two columns, a description when the item has one, a 1-unit light grey rim. GearIsp.gek sets _h, the
    # rows' places, the picture's place / size and every string; it is dragged by its title.
    on = X('<copy src="me()" trait="_on"/>')
    iw = ISP_W - 2
    # 0.41c: the 3D model's camera cut (GearI3d.gek -> OVUM.dll OVUM:IspPort): _vp 1 = cut, _vl _vr _vt _vb the picture
    # area (0..1 of the screen from the bottom left), answer _vok; _rfh / _rfl the overlay reference's form id
    w = L.rect('Isp', 540, 200, depth=42, visible=on, _on=0, _w=ISP_W, _h=ISP_SY + 100, _ds=0,
               _vp=0, _vl=0, _vr=1, _vt=1, _vb=0, _vok=0, _rfh=0, _rfl=0)
    w.image('Bg', 0, 0, parent('_w'), parent('_h'), color=ISP_BG + (250,), depth=1)
    w.image('Rim', 0, 0, parent('_w'), 1, color=ISP_RULE, depth=1.1)
    w.image('TB', 1, 1, iw, ISP_TH - 1, color=ISP_TITLE, depth=1.1)
    w.image('Gl', 5, 4, 12, 12, tex=BK + 'isp_glass.dds', color=ISP_ICON, depth=2)
    w.text('N', 22, bank_y(ISP_TH / 2 + 1), font=2, zoom=46, color=ISP_NAME, wrap=iw - 50, depth=3)
    c = w.rect('Cls', ISP_W - 19, 2, depth=2, _hov=0)
    c.image('F', 0, 0, 16, 16, color=ISP_X, depth=1)
    c.image('H', 0, 0, 16, 16, color=ISP_X_HOT, depth=1.2, visible='_hov')
    c.text('T', 8, bank_y(8), 'X', font=2, zoom=46, justify=2, color=ISP_X_INK, depth=2)
    w.text('Pa', 6, bank_y(ISP_TH + 10), font=2, zoom=46, color=ISP_PATH, depth=3)
    w.image('WgI', ISP_W - 70, ISP_TH + 4, 11, 11, tex=BK + 'st_wg.dds', color=ISP_ICON, depth=2)
    w.text('Wg', ISP_W - 6, bank_y(ISP_TH + 10), font=2, zoom=46, justify=4, color=ISP_NAME, depth=3)
    w.image('PB', 1, ISP_PY, iw, ISP_PH, color=ISP_BG, depth=1.1)
    w.image('PS', 1, ISP_PY, iw, ISP_PH, tex=BK + 'istripe.dds', color=ISP_STRIPE, depth=1.2)
    w.image('PR', 1, ISP_PY + ISP_PH, iw, 1, color=ISP_RULE, depth=1.3)
    w.image('I', 0, 0, 64, 64, tex=NONE, depth=4)
    rows = w.rect('Rows', 0, 0, depth=2)
    k = rows.repeat('K', ISP_ROWS, 8, ISP_SY, visible=X('<copy src="me()" trait="_has"/>'), depth=1, _has=0)
    k.image('B', 0, 0, ISP_CW, 18, color=INF_ROW, depth=1)
    k.image('Ic', 5, 3, 12, 12, tex=BK + 'st_fx.dds', color=INF_ICON, depth=2)
    k.text('L', 23, bank_y(10), font=2, zoom=46, color=INF_LABEL, depth=3)
    k.text('V', ISP_CW - 6, bank_y(10), font=2, zoom=46, justify=4, color=INF_INK, depth=3)
    w.image('DR', 1, ISP_SY, iw, 1, color=ISP_RULE, depth=1.3, visible='_ds')
    w.image('E1', 0, 0, parent('_w'), 1, color=ISP_EDGE, depth=6)
    w.image('E2', 0, parent('_h', '<add>-1</add>'), parent('_w'), 1, color=ISP_EDGE, depth=6)
    w.image('E3', 0, 0, 1, parent('_h'), color=ISP_EDGE, depth=6)
    w.image('E4', parent('_w', '<add>-1</add>'), 0, 1, parent('_h'), color=ISP_EDGE, depth=6)
    w.text('D', 8, ISP_SY, font=2, zoom=46, color=ISP_DESC, wrap=iw - 16, depth=3, visible='_ds')


CARD_Y = 280
QUICK_X = 636           # Q0 .. Q7: 8 x 50 at a 55 pitch, centred on the screen


def selected(L):
    # 0.46: down to the page's foot, the picture stage 250 high instead of 142
    w, h = MID_W, BOTTOM - CARD_Y       # 410 x 608
    stage, name, strip = 46, 316, 370
    c = L.rect('Cd', MID, CARD_Y, depth=6, _has=0, _act=0, _ix=22, _iy=stage + 10, _iw=w - 44, _ih=230)
    c.image('Base', 0, 0, w, h, color=(4, 7, 9, 137), depth=1)
    heading(c, 'Hd', 0, 0, w, 'SELECTED')
    c.text('Hk', w - 14, 15, justify=4, color=SILVER, zoom=58, visible='_has')
    c.image('Stage', 12, stage, w - 24, 250, tex=art('inspect'), depth=3)
    c.image('I', 0, 0, 1, 1, tex=NONE, depth=4, visible='_has')
    c.text('Em', w / 2, stage + 120, 'SELECT AN ITEM', justify=2, color=MUTED, zoom=70,
           visible=parent('_has', '<eq>0</eq>'))
    c.text('Nm', 14, name, font='B', color=PAPER, zoom=84, wrap=w - 28, visible='_has')
    c.image('Strip', 0, strip, w, 62, color=(5, 7, 9, 129), depth=2, visible='_has')
    c.image('Rule', 12, strip, w - 24, HAIR, color=RULE, depth=3, visible='_has')
    # Keep the four keys writable too. The fourth field varies by item type.
    for i, (key, x) in enumerate(zip(('WEIGHT', 'VALUE', 'CONDITION', 'COUNT'), (14, 108, 205, 318))):
        c.text('K%d' % i, x, strip + 14, key, color=MUTED, zoom=53, visible='_has')
        c.text('V%d' % i, x, strip + 39, font='B', color=SILVER, zoom=78, visible='_has')
    c.text('Inf', 14, strip + 80, color=SILVER, wrap=w - 28, zoom=66, visible='_has')
    b = c.rect('Ab', 12, h - 54, depth=8, visible='_act', _hov=0, _hw=176, _hh=42)
    b.image('Plate', 0, 0, 176, 42, tex=OV + 'index_tab.dds', color=(204, 210, 174), depth=1)
    b.image('Hot', 0, 0, 176, 42, tex=OV + 'index_tab.dds', color=(242, 242, 208),
            depth=2, visible='_hov')
    b.text('L', 88, 17, font='B', justify=2, color=INK, zoom=75)
    bench_A.keys(c, w, h)
    # 0.59: the hint gives way to REPAIR / MODS when the item has them (Kr / Km _has)
    c.text('Rh', w - 14, h - 35.5, 'RIGHT CLICK   MORE ACTIONS', justify=4, color=MUTED, zoom=53,
           visible=parent('_act', '<mul><copy src="sibling(Kr)" trait="_has"/><mul>-1</mul><add>1</add></mul>'))


def inventory(L):
    L.image('IvGlass', RIGHT, TOP, IV_W, BOTTOM - TOP, color=(4, 7, 9, 81), depth=1)
    heading(L, 'Iv', RIGHT, TOP, IV_W, 'INVENTORY')
    # 0.36b (Bald picked "GEAR 的 CAPS 前加瓶蓋"): B.A.N.K.'s cap glyph (icons_src cur.png -> gear_cur, its warm
    # CAP tint 0xB8B4A8, 14 units like B.A.N.K.'s price caps) in front of "CAPS n". Right to left: IvC ends at
    # the grid's right edge, Cu sits 3 units left of IvC's rendered width, IvW ends 14 units left of Cu - all follow
    # the text widths.
    L.text('IvC', GRID_X + COLS * CS, TOP + 15, justify=4, color=SILVER, zoom=60)
    L.image('Cu', X('<copy src="sibling(IvC)" trait="x"/><sub><copy src="sibling(IvC)" trait="width"/></sub>'
                    '<sub>19</sub>'), TOP + 12.5, 16, 16, tex=art('cur'), color=(0xB8, 0xB4, 0xA8), depth=5)
    L.text('IvW', X('<copy src="sibling(Cu)" trait="x"/><sub>14</sub>'), TOP + 15, justify=4, color=SILVER, zoom=60)
    # 0.33 (Claude, Bald: "remove page stuff, add scroll bar, use smooth scroll"): no PREV / NEXT / page line

    # 0.36 (Bald: "this stuff, also use bank one look"): the category column is B.A.N.K.'s style A filter column
    # (tools/bank/gen_frame.py, owner fixes 18:10x-18:12x): no strip behind it; each button a block with ONE 10-unit
    # chamfered top corner on the side facing the screen middle (top left here, like B.A.N.K.'s stash column), drawn
    # as top strip + low part + corner triangle (gear_filter_cut = B.A.N.K.'s cut_br). Dark 0x111314 when the
    # category is empty, 0x3A3D3F when the player carries something of it (_has, GearList.gek), light grey 0xB4B8B9
    # when picked (_act), widened so it touches the grid, with a soft black shade where they meet. Hover: PAPER
    # alpha 13. Icon white (dark ink on the picked one), alpha 80 / 255 by _has. 34 wide, 38 pitch, 4 from the grid.
    size, pitch, chamfer = 34, 38, 10
    x = GRID_X - size - 4

    def trap(f, name, w, colour, depth, visible=None):
        f.image(name, chamfer, 0, w - chamfer, chamfer, color=colour, depth=depth, visible=visible)
        f.image(name + 'Low', 0, chamfer, w, size - chamfer, color=colour, depth=depth, visible=visible)
        f.image(name + 'Cut', 0, 0, chamfer, chamfer, tex=art('filter_cut'), color=colour, depth=depth,
                visible=visible)

    ink = X(''.join('<%s><copy src="parent()" trait="_act"/><mul>%d</mul><add>255</add></%s>' % (c, v - 255, c)
                    for c, v in (('red', 0x17), ('green', 0x19), ('blue', 0x1A)))
            + '<alpha><copy src="parent()" trait="_has"/><mul>175</mul><add>80</add></alpha>')
    for i, (label, icon) in enumerate(FILTERS):
        key = 'F%d' % i
        f = L.rect(key, x, GRID_Y + pitch * i, depth=6, _hov=0, _act=0, _has=0, _hw=size, _hh=size)
        trap(f, 'Idle', size, (0x11, 0x13, 0x14), 1)
        trap(f, 'Has', size, (0x3A, 0x3D, 0x3F), 1.2, '_has')
        trap(f, 'On', GRID_X - x, (0xB4, 0xB8, 0xB9), 1.4, '_act')
        f.image('OnShade', GRID_X - x - 10, 0, 10, size, tex='interface\\shared\\line\\fade_to_left.dds',
                color=(0, 0, 0, 95), depth=1.6, visible='_act')
        f.image('Hot', 0, 0, size, size, color=(0xDD, 0xDF, 0xDB, 13), depth=1.8, visible='_hov')
        f.image('Symbol', (size - 25) / 2, (size - 25) / 2, 25, 25, tex=art('bcat_' + icon), color=ink, depth=4)
        # 0.37 (Bald: "make ovum use same icon, bank one"): the symbols are B.A.N.K.'s own filter icons
        # (tools/bank/icons_src cat_all / cat_wpn / cat_gear / cat_aid / cat_ammo / cat_misc -> art/gear_bcat_<filter>).
        # Preserve the filter names without putting tiny text under the icons.
        L.text('FilterName%d' % i, RIGHT + 136, TOP + 15.5, label, color=SAGE, zoom=56,
               visible=X('<copy src="sibling(%s)" trait="_hov"/>' % key))

    # The 13 x 14 lattice shares the exact origin and extent used for packing.
    L.text('Ge', GRID_X + COLS * CS / 2, GRID_Y + ROWS * CS / 2 - 4, 'NO ITEMS',
           justify=2, color=MUTED, zoom=68, visible=parent('_gn', '<eq>0</eq>'))
    # 0.33 (Claude, smooth scroll): Gi is a clip window over the 13 x 14 view; the long grid scrolls under it. The game
    # sets Gi _gs = how far it is scrolled (units, 0 .. (rows in all - 14) x _cs, gliding to where the wheel / the
    # scroll bar asks) and every tile in it sits at y = its place in the long grid (_ry) - _gs, so one trait moves them
    # all. Gg = S.A.C.K.'s grid picture (sackgrid.py, 15 rows: the view plus the row coming in), _ry set to the top of
    # the first row in view.
    g = L.window('Gi', GRID_X, GRID_Y, CS * COLS, CS * ROWS, depth=8, _cs=CS, _cols=COLS, _rows=ROWS, _gs=0)
    scrolled = X('<copy src="me()" trait="_ry"/><sub><copy src="parent()" trait="_gs"/></sub>')
    # 0.32 (Bald: "inv block look stuff use same rule as sack and bank"): S.A.C.K.'s grid - plate, cells, slot lights
    # and grid lines in its default colours, one picture made by sackgrid.py
    g.image('Gg', 0, scrolled, CS * COLS, CS * (ROWS + 1), tex=art('sackgrid'), depth=1, _ry=0)
    t = g.repeat('C', POOL, 0, scrolled, depth=3, visible=X('<copy src="me()" trait="_has"/>'), batch=2,
                 _has=0, _ry=0, _w=CS - 1, _h=CS - 1, _r=40, _g=42, _b=41, _a=200, _cv=0)
    # 0.32 (Claude, S.A.C.K. / B.A.N.K. rules): a flat plate in S.A.C.K.'s category colour (SackCat*, R G B A set by
    # GearPage.gek from S.A.C.K.'s [Palette]) and a 1.34-unit outline on the grid lines round the item (SackItemRim)
    tint = X(''.join('<%s><copy src="parent()" trait="_%s"/></%s>'
                     % (ch, ch[0], ch) for ch in ('red', 'green', 'blue'))
             + '<alpha><copy src="parent()" trait="_a"/></alpha>')
    w, h = parent('_w'), parent('_h')
    t.image('B', 0, 0, w, h, tex='FORESKIN\\white.dds', color=tint, depth=1)
    rim = (76, 83, 84)
    t.image('Rt', -1, -1, parent('_w', '<add>2.34</add>'), 1.34, tex='FORESKIN\\white.dds', color=rim, depth=1.5)
    t.image('Rb', -1, h, parent('_w', '<add>2.34</add>'), 1.34, tex='FORESKIN\\white.dds', color=rim, depth=1.5)
    t.image('Rl', -1, -1, 1.34, parent('_h', '<add>2.34</add>'), tex='FORESKIN\\white.dds', color=rim, depth=1.5)
    t.image('Rr', w, -1, 1.34, parent('_h', '<add>2.34</add>'), tex='FORESKIN\\white.dds', color=rim, depth=1.5)
    t.image('I', 0, 0, 1, 1, tex=NONE, depth=2)
    # 0.33: in the clip window texts are left-justified, placed by their own width (docs/NOTES.md: a clipped text
    # that is not left-justified was cut wrongly)
    right = parent('_w', '<add>-4</add><sub><copy src="me()" trait="width"/></sub>')
    t.text('K', right, 5.5, font='B', justify=1, color=PAPER, zoom=40, depth=5)
    t.text('N', right, parent('_h', '<add>-10</add>'), font='B', justify=1, color=PAPER,
           zoom=45, visible='_cv', depth=5)
    # 1.0.0 rc2 (Bald 2027-01-01: "how player know a weapon is modify"): the weapon-mod mark bottom left, 32 x 8, the
    # same picture as S.A.C.K. / B.A.N.K. (mods_1..3.dds = the number of mods fitted); GearPage.gek sets its texture,
    # none.dds when the copy has no mods
    t.image('Mm', 3, parent('_h', '<add>-11</add>'), 32, 8, tex=NONE, depth=4)

    # 0.33: the scroll bar right of the grid. The game sets Sb _on (more rows than the view), _ty / _th (thumb top /
    # height in Sb units), _hov. A press on it jumps there and drags; the wheel scrolls 2 rows.
    sb = L.rect('Sb', GRID_X + CS * COLS + 2, GRID_Y, depth=6, visible=X('<copy src="me()" trait="_on"/>'),
                _on=0, _hov=0, _ty=0, _th=CS * ROWS, _hw=12, _hh=CS * ROWS)
    sb.image('Track', 4, 0, 4, CS * ROWS, color=(195, 207, 208, 26), depth=1)
    sb.image('Th', 3, X('<copy src="parent()" trait="_ty"/>'), 6, X('<copy src="parent()" trait="_th"/>'),
             color=X('<red><copy src="parent()" trait="_hov"/><mul>50</mul><add>150</add></red>'
                     '<green><copy src="parent()" trait="_hov"/><mul>49</mul><add>160</add></green>'
                     '<blue><copy src="parent()" trait="_hov"/><mul>-5</mul><add>164</add></blue><alpha>255</alpha>'),
             depth=2)

    # Separate edges keep the stroke the same weight on a cartridge and a long gun.
    for key, tint, line, z in (('Sf', SAGE, 2, 12), ('Hf', (233, 239, 240, 202), 1, 13)):
        f = g.rect(key, 0, scrolled, depth=z, visible=X('<copy src="me()" trait="_on"/>'),
                   _w=CS - 1, _h=CS - 1, _on=0, _ry=0)
        minus = '<add>-%d</add>' % line
        f.image('T', 0, 0, w, line, color=tint)
        f.image('D', 0, parent('_h', minus), w, line, color=tint)
        f.image('L', 0, 0, line, h, color=tint)
        f.image('R', parent('_w', minus), 0, line, h, color=tint)
    # 0.41 placeholder (Claude): the dimmed grid item while it is dragged (scripts set x _ry _w _h _on)
    d = g.rect('Dm', 0, scrolled, depth=14, visible=X('<copy src="me()" trait="_on"/>'), _w=CS - 1, _h=CS - 1,
               _on=0, _ry=0)
    d.image('B', 0, 0, w, h, color=(3, 5, 6, 170), depth=1)


def pouches(L):
    L.image('Pockets', MID, TOP, MID_W, 216, color=(4, 7, 9, 74), depth=1)
    for name, title, y, note in (('Am', 'AMMO', TOP, 'BY QUANTITY'),
                                  ('Ad', 'AID', TOP + 112, 'MEDS AND CHEMS FIRST')):
        height = 36 if y == TOP else 32
        heading(L, name, MID, y, MID_W, title, height)
        L.text(name + 'Info', MID + MID_W - 14, y + height / 2 - 3, note,
               color=MUTED, justify=4, zoom=52)
    # These icons fill the *whole* hit area. Put the corner shade over their
    # artwork, with counts and key labels on top.
    for prefix, count, x, y, size, step, colour in (
            ('A', 7, MID, TOP + 46, 56, 59, (55, 49, 30, 184)),
            ('D', 7, MID, TOP + 154, 56, 59, (59, 40, 32, 182)),
            ('Q', 8, QUICK_X, 905, 50, 55, (39, 45, 47, 186))):
        # 0.33 (Claude): A tiles have _ld = the ammo loaded in the weapon now (GearPouch.gek), shown by the Ld bar
        extra = {'_ld': 0} if prefix == 'A' else {}
        t = L.repeat(prefix, count, x, y, dx=step, depth=6,
                     _has=0, _hov=0, _cv=0, _hw=size, _hh=size, **extra)
        t.image('Bed', 0, 0, size, size, tex=art('cell'), depth=1)
        t.image('B', 0, 0, size, size, color=colour, depth=2, visible='_has')
        t.image('I', 0, 0, 1, 1, tex=NONE, depth=3, visible='_has')
        t.image('Shade', 0, 0, size, size, tex=art('thumb'), depth=4, visible='_has')
        t.image('Hot', 0, 0, size, size, tex=art('focus'), depth=5, visible='_hov')
        if prefix == 'A':
            t.image('Ld', 0, size - 3, size, 3, color=SAGE, depth=5.5, visible='_ld')
        t.text('K', size - 3, 5, font='B', justify=4, color=PAPER, zoom=35 if prefix == 'Q' else 40,
               depth=6, visible='_has')
        t.text('N', size - 4, size - 10, font='B', justify=4, color=PAPER, zoom=45, depth=6, visible='_cv')
        if prefix == 'Q':
            t.image('Key', 0, 0, 12, 13, tex=art('key'), depth=7)
            t.text('Ky', 5.5, 4, font='B', justify=2, color=INK, zoom=42, depth=8)


def footer(L):
    # 0.46: the quick keys sit in the middle of the footer strip (y 900 .. 960), the free part between the key hint and
    # the two buttons
    L.text('QuT', QUICK_X - 14, 927, 'QUICK USE', justify=4, color=SILVER, zoom=62)
    for i, (label, x, width, icon, colour) in enumerate(STATS):
        st = L.rect('St%d' % i, x, STAT_Y, depth=6, _fr=0)
        st.image('Icon', 0, 0, 12, 12, tex=OV + icon + '.dds', color=colour, depth=2)
        st.text('L', 14, 4, label, font='B', color=SILVER, zoom=39)
        st.text('V', 0, 22, font='B', color=colour, zoom=55 if i < 2 else 60)
        st.image('Track', 0, 37, width, 1.5, color=(89, 97, 95, 133), depth=1)
        st.image('Fill', 0, 37, parent('_fr', '<mul>%d</mul>' % width), 1.5, color=colour, depth=2)


def build():
    L = Look('gear')
    equipment(L)
    others(L)
    pouches(L)
    selected(L)
    inventory(L)
    footer(L)
    dragging(L)
    inspect(L)
    bench_A.repair(L)
    bench_A.modding(L)
    bench_A.amount(L)
    return L
