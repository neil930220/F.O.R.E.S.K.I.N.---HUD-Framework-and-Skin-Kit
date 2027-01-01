"""O.V.U.M. MAP page - look A.  THIS IS THE LOOK FILE: ChatGPT owns it (layout, colours, fonts, pictures).

Run `python3 make.py` after editing (then `python3 check.py` and `python3 preview.py --page map`). API: see
looklib.py's top. 0.46: the page is the whole 16:9 screen, 1706 x 960 HUD units (960 = screen height), its tiles sit at
0, 0 in the panel (top-level x / y = panel units). Free area x 24 .. 1682, y 52 .. 888: the tab strip is above it, the
footer line at y 900 below it (the panel look draws them; the key hint line in the footer is the panel's).

CONTRACT (check.py enforces it) - the game's scripts and OVUM.dll write into these tiles, so keep their NAMES, KINDS
and the listed children / traits; position, size, colour, font, zoom, depth, pictures and anything else are yours.
  Mw      the map window, L.window(...): a SQUARE anywhere on the page (0.46: the scripts that zoom, drag and pick
          markers read its x / y / width - plain numbers), traits _sz _ox _oy (the map picture's size / offset -
          scripts move it, they start at 1.25 x the side and -0.125 x the side), visible
          X('<copy src="parent()" trait="_ok"/><eq>1</eq>') (shown when there is a map), trait _lm (0 world map,
          1 local map - the script sets it). Everything in it:
    Mi    image, the world map picture (the script sets its file): keep x / y / width / height = MAP_PIC below and
          visible = WORLD_ONLY (hidden on the local map).
    Lt0..Lt24  images, the LOCAL map: the game's own picture of each of the 5 x 5 cells around the player (OVUM.dll
          puts it in): traits _fx _fy (top-left, 0..1 of the map picture) _fw _fh (size, same unit) _has; keep
          visible=USED, x / y = AT('x', 0) / AT('y', 0), width / height = LT_W / LT_H. Make them with L.image_repeat
          (25 of them). Colour = the tint of the game's grey local map picture.
    Mk0..Mk359  images, the map markers (OVUM.dll sets each one's picture = the game's marker icon): traits _fx _fy
          _has _tr (can fast travel), keep visible=USED and x / y = AT('x', half width) / AT('y', half height) -
          the marker's middle sits on its place. Make them with L.image_repeat (360 of them).
    Hr Hs rects  the hover box (under the markers) and the picked-marker frame: traits _fx _fy _has, visible=USED,
          x / y = AT(..) with half their size.
    Qt0..Qt8  rects (0.55: 9, the own marker and TASKS' eight targets), quest targets + the player's own marker (_own 1): traits _fx _fy _has _own, visible=USED,
          x / y = AT(..). Show the own one differently with visible copies of _own (children A / Ow below).
    Pc    rect, the player: traits _fx _fy _has _rz, visible=USED, x / y = AT(..., 11). Child A image, the arrow
          pointing up, turned by rotateangle = a copy of Pc's _rz (OVUM.dll: radians, + = counter-clockwise, 0 north).
  Mx      text  "NO MAP HERE" / "OVUM.dll missing" message (shown when Mw is not)
  Wn Lc   text  the world name, the player's place ("NEAR GOODSPRINGS")
  Ct Cn Ck text the marker card: its heading (UNDER CURSOR / PICKED / NEAREST), name, kind line
  Cb      rect  the card's button FAST TRAVEL / REMOVE MARKER: visible='_sb', traits _hov, _hw _hh = click area.
          Child L text (the script sets it).
  Qh Qn   text  "TRACKED QUEST", the quest name
  Qo0..Qo5 rect objectives of the tracked quest: trait _has (keep visible=USED). Child T text (wrapwidth!).
  Cc      text  the zoom ("ZOOM x1.0"; 0.54: the counts are in the header)
  Fv0 Fv1 Fv2 text  header figures: "2 / 187" places found, places to travel to, the time "14:32";  Fk2 text the date
  Z0 Z1 Z2 rect ZOOM + / ZOOM - / ON ME: traits _hov, _hw _hh = click area.
  Z3      rect  WORLD MAP / LOCAL MAP switch: traits _hov, _hw _hh = click area. Child L text (the script sets it).
All clickable tiles (Cb Z0 Z1 Z2 Z3) sit directly on the page (top level); their click areas may not overlap each
other or the map window. Every tile inside Mw gets <clips>1</clips> by itself (L.window). Names OVUM.dll looks up
(Map OVUM OVPV HSF_Root P O Mw Pc Hr Gl Pv) are not allowed for any other tile.
"""
from looklib import Look, X

OV = 'FORESKIN\\Addons\\OVUM\\'
PAPER = (232, 232, 219)
STEEL = (204, 214, 218)
MUTED = (177, 189, 191)
INK = (25, 28, 24)
SAGE = (203, 211, 168)
RULE = (197, 208, 211, 43)
GLASS = (4, 7, 9, 149)
HAIR = 2 / 3
# 0.46 (Claude, Bald 12-22 "cover the whole screen with o.v.u.m"): the map is a square over the page's full height.
LEFT, TOP, BOTTOM, EDGE = 24, 52, 888, 1682
SIDE = BOTTOM - TOP                     # 836
RIGHT = LEFT + SIDE + 18                # 878
WIDTH = EDGE - RIGHT                    # 804
USED = X('<copy src="me()" trait="_has"/>')


def art(name):
    return OV + name + '.dds'


def flag(trait, off, on, source='parent()'):
    return X(''.join('<%s><copy src="%s" trait="%s"/><mul>%d</mul><add>%d</add></%s>'
                     % (ch, source, trait, b - a, a, ch)
                     for ch, a, b in zip(('red', 'green', 'blue'), off, on)) + '<alpha>255</alpha>')


def AT(axis, half):
    """a map thing's x (axis 'x') or y: its place _fx / _fy (0..1 of the map picture, OVUM.dll / the scripts write it)
    x the picture size + the picture offset - half its own size (so its middle sits on the place). Keep using it."""
    return X('<copy src="me()" trait="_f%s"/><mul><copy src="parent()" trait="_sz"/></mul>'
             '<add><copy src="parent()" trait="_o%s"/></add><sub>%s</sub>' % (axis, axis, half))


# the local map cell pictures: their size _fw / _fh (0..1 of the map picture) x the picture size (keep)
LT_W = X('<copy src="me()" trait="_fw"/><mul><copy src="parent()" trait="_sz"/></mul>')
LT_H = X('<copy src="me()" trait="_fh"/><mul><copy src="parent()" trait="_sz"/></mul>')
# the world map picture is hidden on the local map (keep)
WORLD_ONLY = X('<copy src="parent()" trait="_lm"/><eq>0</eq>')

# the map picture fills _sz x _sz at _ox / _oy in the window (keep)
MAP_PIC = dict(x=X('<copy src="parent()" trait="_ox"/>'), y=X('<copy src="parent()" trait="_oy"/>'),
               w=X('<copy src="parent()" trait="_sz"/>'), h=X('<copy src="parent()" trait="_sz"/>'))


def chart(L):
    L.image('Mb', LEFT, TOP, SIDE, SIDE, color=(9, 14, 15, 222))
    L.text('Mx', LEFT + SIDE / 2, TOP + SIDE / 2 - 8, font='B', justify=2, color=STEEL, zoom=76, wrap=SIDE - 60)
    w = L.window('Mw', LEFT, TOP, SIDE, SIDE, depth=2, visible=X('<copy src="parent()" trait="_ok"/><eq>1</eq>'),
                 _sz=SIDE * 1.25, _ox=-SIDE * .125, _oy=-SIDE * .125, _lm=0)
    w.image('Mi', **MAP_PIC, color=(192, 197, 170), visible=WORLD_ONLY)
    w.image_repeat('Lt', 25, AT('x', 0), AT('y', 0), LT_W, LT_H, color=(148, 163, 156), depth=1,
                   visible=USED, batch=5, _fx=0, _fy=0, _fw=0.2, _fh=0.2, _has=0)

    # Only the local cells need a grid. Both scales share fixed edge graduations.
    # 0.32 (Claude, Bald: "local map remove the grid line stuff"): no graticule over the local map
    w.image('Lens', 0, 0, SIDE, SIDE, tex=art('mp_lens'), depth=3)
    w.image('Ruler', 0, 0, SIDE, SIDE, tex=art('mp_bezel'), depth=4)
    h = w.rect('Hr', AT('x', 17), AT('y', 17), depth=5, visible=USED, _fx=0, _fy=0, _has=0)
    h.image('B', 0, 0, 34, 34, tex=art('mp_hover'))
    w.image_repeat('Mk', 360, AT('x', 12), AT('y', 12), 24, 24, depth=6, visible=USED,
                   color=flag('_tr', (197, 214, 221), (240, 235, 172), 'me()'),
                   batch=10, _fx=0, _fy=0, _has=0, _tr=0)
    s = w.rect('Hs', AT('x', 19), AT('y', 19), depth=7, visible=USED, _fx=0, _fy=0, _has=0)
    s.image('Frame', 0, 0, 38, 38, tex=art('mp_select'))
    q = w.repeat('Qt', 9, AT('x', 13), AT('y', 13), depth=8, visible=USED, _fx=0, _fy=0, _has=0, _own=0)
    q.image('A', 0, 0, 26, 26, tex=art('mp_quest'), visible=X('<copy src="parent()" trait="_own"/><eq>0</eq>'))
    q.image('Ow', 0, 0, 26, 26, tex=art('mp_pin'), visible=X('<copy src="parent()" trait="_own"/><eq>1</eq>'))
    p = w.rect('Pc', AT('x', 11), AT('y', 11), depth=9, visible=USED, _fx=0, _fy=0, _has=0, _rz=0.0001)
    # 0.55 (Bald: "change the shape"): one arrow that turns with the player (_rz, radians, + = counter-clockwise)
    p.image('A', -7, -7, 36, 36, tex=art('mp_arrow'), rotateangle=X('<copy src="parent()" trait="_rz"/>'),
            rotateaxisx=18, rotateaxisy=18)


HEAD_H = 140
CARD_Y, CARD_H = TOP + HEAD_H + 12, 152         # 204 .. 356
QUEST_Y, QUEST_H = CARD_Y + CARD_H + 12, 428    # 368 .. 796
BAND = 37
ROW = 45


def heading(L):
    L.image('Rh', RIGHT, TOP, WIDTH, HEAD_H, color=(7, 10, 11, 232))
    # 0.54 (Bald 12-29: no picture here, "A"): faint contour lines and three figures
    L.image('Contour', EDGE - 540, TOP, 540, HEAD_H, tex=art('mp_contour'), color=(196, 214, 196, 38), depth=2)
    L.image('HeadLine', RIGHT, TOP + HEAD_H - 1, WIDTH, 1, color=(203, 211, 168, 70), depth=3)
    L.image('Fold', RIGHT + 20, TOP + 26, 24, 24, tex=art('mp_fold'), color=SAGE, depth=4)
    for i, label in enumerate(('WORLD MAP', 'LOCAL MAP')):
        L.text('Mode%d' % i, RIGHT + 54, TOP + 34, label, font='B', zoom=70, color=SAGE,
               visible=X('<copy src="sibling(Mw)" trait="_lm"/><eq>%d</eq>' % i))
    L.text('Wn', RIGHT + 20, TOP + 71, font='B', zoom=122, wrap=345, color=(243, 241, 227))
    for i, (x, label) in enumerate(((1275, 'PLACES FOUND'), (1424, 'CAN TRAVEL'), (1553, ' '))):
        L.image('Fl%d' % i, x - 17, TOP + 27, HAIR, 88, color=RULE, depth=3)
        L.text('Fv%d' % i, x, TOP + 51, font='B', zoom=112, color=(243, 241, 227))
        L.text('Fk%d' % i, x, TOP + 90, label, zoom=62, color=MUTED)


def band(L, name, icon, y, height):
    L.image(name + 'Glass', RIGHT, y, WIDTH, height, color=GLASS)
    L.image(name + 'Band', RIGHT, y, WIDTH, BAND, color=(4, 6, 9, 180), depth=3)
    L.image(name + 'Icon', RIGHT + 19, y + 8, 21, 21, tex=art(icon), color=STEEL, depth=4)
    L.text(name, RIGHT + 52, y + 14, font='B', color=STEEL, zoom=66)


def marker(L):
    band(L, 'Ct', 'nav_map', CARD_Y, CARD_H)
    L.text('Cn', RIGHT + 20, CARD_Y + 58, font='B', zoom=96, color=PAPER, wrap=530)
    L.text('Ck', RIGHT + 20, CARD_Y + 115, zoom=65, color=MUTED, wrap=WIDTH - 40)
    b = L.rect('Cb', EDGE - 238, CARD_Y + 52, depth=6, visible='_sb', _hov=0, _hw=222, _hh=44)
    b.image('Plate', 0, 0, 222, 44, tex=art('index_tab'), color=SAGE)
    b.image('Hot', 0, 0, 222, 44, tex=art('index_tab'), color=(245, 244, 222), depth=2, visible='_hov')
    b.image('Arrow', 14, 11, 22, 22, tex=art('mp_go'), color=INK, depth=3)
    b.text('L', 122, 18, 'FAST TRAVEL', font='B', justify=2, zoom=68, color=INK)


def quest(L):
    band(L, 'Qh', 'tk_flag', QUEST_Y, QUEST_H)
    # the relief keeps its 832 : 256 shape, at the foot of the panel
    L.image('Relief', RIGHT, QUEST_Y + QUEST_H - WIDTH * 256 / 832, WIDTH, WIDTH * 256 / 832, tex=art('tk_relief'),
            depth=2)
    L.text('Qn', RIGHT + 20, QUEST_Y + 53, font='B', color=SAGE, zoom=88, wrap=WIDTH - 40)
    o = L.repeat('Qo', 6, RIGHT, QUEST_Y + 86, dy=ROW, depth=6, visible=USED, _has=0)
    o.image('Base', 0, 0, WIDTH, ROW - 1, color=(52, 55, 57, 115))
    o.image('Diamond', 20, 11, 21, 21, tex=art('mp_quest'), depth=2)
    o.text('T', 55, 13, zoom=66, wrap=WIDTH - 75, color=PAPER)

    # 0.46: room for all six objectives and the key below them
    k = L.rect('Key', RIGHT, QUEST_Y + 86 + 6 * ROW + 6, depth=5)
    k.image('Line', 20, 0, WIDTH - 40, HAIR, color=RULE)
    for i, (x, symbol, label) in enumerate(((20, 'arrow', 'YOU'), (170, 'quest', 'QUEST TARGET'),
                                             (400, 'pin', 'YOUR MARKER'), (640, 'select', 'PICKED'))):
        k.image('Sign%d' % i, x, 20, 24, 24, tex=art('mp_' + symbol), depth=2)
        k.text('Label%d' % i, x + 34, 27, label, font='B', zoom=62, color=STEEL)


def controls(L):
    y = QUEST_Y + QUEST_H + 10
    L.image('Position', RIGHT + 17, y, 22, 22, tex=art('tk_track'), color=SAGE)
    L.text('Lc', RIGHT + 50, y + 6.5, zoom=66, font='B', color=PAPER, wrap=340)
    L.text('Cc', EDGE - 14, y + 6.5, zoom=61, justify=4, color=STEEL)
    pitch, w, h = (WIDTH + 8) / 4, (WIDTH + 8) / 4 - 8, 48
    for i, (label, icon) in enumerate((('ZOOM IN', 'mp_near'), ('ZOOM OUT', 'mp_far'),
                                       ('ON ME', 'tk_track'), ('LOCAL MAP', 'mp_layers'))):
        z = L.rect('Z%d' % i, RIGHT + i * pitch, BOTTOM - h, depth=6, _hov=0, _hw=w, _hh=h)
        z.image('Plate', 0, 0, w, h, color=(14, 17, 19, 200) if i != 3 else (49, 54, 44, 194))
        z.image('Rim', 0, 0, w, HAIR, color=RULE, depth=2)
        z.image('Hot', 0, 0, w, h, tex=art('index_tab'), color=SAGE, depth=3, visible='_hov')
        ink = flag('_hov', STEEL if i != 3 else SAGE, INK)
        z.image('Glyph', 18, 12, 24, 24, tex=art(icon), color=ink, depth=4)
        z.text('L', w / 2 + 14, 19.5, label, font='B', justify=2, color=ink, zoom=69)


def build():
    L = Look('map')
    chart(L)
    heading(L)
    marker(L)
    quest(L)
    controls(L)
    return L
