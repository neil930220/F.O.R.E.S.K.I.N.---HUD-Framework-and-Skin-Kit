"""O.V.U.M. TASKS page - look A.  THIS IS THE LOOK FILE: ChatGPT owns it (layout, colours, fonts, pictures).

Run `python3 make.py` after editing (then `python3 check.py` and `python3 preview.py --page tasks`). API: see
looklib.py's top. 0.46: the page is the whole 16:9 screen, 1706 x 960 HUD units (960 = screen height), its tiles sit at
0, 0 in the panel (top-level x / y = panel units). Free area x 24 .. 1682, y 52 .. 888: the tab strip is above it, the
footer line at y 900 below it (the panel look draws them; the key hint line in the footer is the panel's).

CONTRACT (check.py enforces it) - the game's scripts write into these tiles, so keep their NAMES, KINDS and the listed
children / traits; position, size, colour, font, zoom, depth, pictures and anything else are yours.
  Ts0 Ts1 rect  sub-tabs OPEN / COMPLETED: traits _act (shown), _hov, _hw _hh = click area from x / y
  Tn      text  the count "12 OPEN" / "30 DONE    2 FAILED"
  R0..R17 rect  quest rows (0.46: 10 .. 20 of them, the game counts them): traits _has (row used - keep visible=X('<copy src="me()" trait="_has"/>')), _hov, _sel,
                _hw _hh = click area. Keep them in one column, the same distance apart (made with L.repeat).
                Children N (quest name), Mk (ACTIVE / FAILED / DONE) text.
  Pb0 Pb1 rect  PREV / NEXT quest page: traits _hov, _hw _hh.   Pg text "1 / 3".
  Nm St Ol Om text  the picked quest's name, state (OPEN / ACTIVE / COMPLETED / FAILED), the objectives line
                ("OBJECTIVES    3 OPEN    2 DONE"), the "+ 4 more done" line
  O0..O9  rect  objective rows: traits _has (keep visible=X('<copy src="me()" trait="_has"/>')), _dn (done). Child T
                text (the objective, up to 108 letters - give it a wrapwidth).
  Bt      rect  the TRACK button: traits _on (shown - keep visible=X('<copy src="me()" trait="_on"/>')), _hov, _has
                (tracked), _hw _hh = click area. Child L text ("TRACK" / "TRACKED  -  UNTRACK").
  Tw      window, the quest mini map (0.54, L.window): traits _has (a map place is known), _sz _ox _oy (map picture size /
          offset in the window). In it: Tm image (map picture, the script sets its file), Tg rect (glow), Td0..Td47
          images (dotted line), Tq0..Tq7 rects (targets, _main 1 = the nearest), Ty rect (the player, _edge 1 = held
          at the edge); all of these: _has, _x _y = their middle in the window. State rect: trait _nl.
  Tk Tp Tx text  "1.4 KM  EAST", "NEAR  NOVAC", "NO PLACE MARKED FOR THIS TASK" (one or the other is a space)
All clickable tiles (Ts0 Ts1 R0..R17 Pb0 Pb1 Bt) sit directly on the page (top level), their click areas may not
overlap. Names OVUM.dll looks up (Map OVUM OVPV HSF_Root P O Mw Pc Hr Gl Pv) are not allowed for any tile.
"""
from looklib import Look, X

OV = 'FORESKIN\\Addons\\OVUM\\'
PAPER = (232, 232, 219)
STEEL = (204, 214, 218)
MUTED = (174, 186, 188)
INK = (25, 28, 24)
SAGE = (203, 211, 168)
AMBER = (255, 196, 92)
ICE = (128, 203, 209)
RULE = (197, 208, 211, 43)
DARK = (4, 7, 9, 142)
HAIR = 2 / 3
# 0.46 (Claude, Bald 12-22 "cover the whole screen with o.v.u.m"): 18 quests in view instead of 14, the picked quest
# over the rest of the page (its picture 348 high instead of 316, 286 at least).
TOP, END, EDGE = 52, 888, 1682
LEFT, LIST_W, DETAIL = 24, 600, 638
WIDTH = EDGE - DETAIL                   # 1044
TABS_H, ROWS, ROW_H = 56, 18, 40
PAGES_Y = TOP + TABS_H + ROWS * ROW_H   # 828
PIC_MIN, PIC_MAX = 286, 348             # the picture with ten objectives / with eight or fewer
BAND_H, OBJ_H = 46, 44
BAND_Y = TOP + PIC_MIN                  # 338
OBJ_Y = BAND_Y + BAND_H                 # 384, ten rows end at 824
USED = X('<copy src="me()" trait="_has"/>')


def art(name):
    return OV + name + '.dds'


def flag(trait, off, on):
    """The same tile switches inks when highlighted or completed."""
    return X(''.join('<%s><copy src="parent()" trait="%s"/><mul>%d</mul><add>%d</add></%s>'
                     % (ch, trait, b - a, a, ch)
                     for ch, a, b in zip(('red', 'green', 'blue'), off, on)) + '<alpha>255</alpha>')


def journal(L):
    L.image('Journal', LEFT, TOP, LIST_W, END - TOP, color=DARK)
    L.image('TabBand', LEFT, TOP, LIST_W, TABS_H, color=(5, 7, 9, 139), depth=2)
    L.image('Rule', LEFT, TOP + TABS_H - HAIR, LIST_W, HAIR, color=RULE, depth=3)
    for i, (x, w, label, icon, pos) in enumerate(((34, 158, 'OPEN', 'tk_flag', 34),
                                                (200, 198, 'COMPLETED', 'tk_done', 20))):
        t = L.rect('Ts%d' % i, x, TOP + 6, depth=6, _act=0, _hov=0, _hw=w, _hh=44)
        t.image('Hot', 0, 5, w, 34, tex=art('index_tab'), color=(113, 122, 103, 154), visible='_hov')
        t.image('Active', 0, 5, w, 34, tex=art('index_tab'), color=(215, 218, 191), depth=2, visible='_act')
        ink = flag('_act', STEEL, INK)
        t.image('Symbol', pos, 12, 20, 20, tex=art(icon), color=ink, depth=3)
        t.text('L', w / 2 + 13, 18.5, label, font='B', zoom=70, justify=2, color=ink)
    L.text('Tn', LEFT + LIST_W - 16, TOP + 25, zoom=60, justify=4, color=STEEL)

    r = L.repeat('R', ROWS, LEFT, TOP + TABS_H, dy=ROW_H, depth=6, visible=USED,
                 _has=0, _hov=0, _sel=0, _hw=LIST_W, _hh=ROW_H)
    r.image('Base', 0, 0, LIST_W, ROW_H, color=(25, 27, 28, 115))
    r.image('Hot', 0, 0, LIST_W, ROW_H, color=(190, 202, 201, 44), visible='_hov', depth=2)
    r.image('Selected', 0, 0, LIST_W, ROW_H, tex=art('tk_strip'), visible='_sel', depth=3)
    r.image('Line', 0, ROW_H - HAIR, LIST_W, HAIR, color=RULE, depth=4)
    r.image('Icon', 15, 10, 20, 20, tex=art('tk_waypoint'), color=flag('_sel', MUTED, INK), depth=5)
    r.text('N', 49, 16.5, color=flag('_sel', PAPER, INK), zoom=68, wrap=455)
    r.text('Mk', LIST_W - 16, 17, justify=4, font='B', color=flag('_sel', SAGE, INK), zoom=57)

    L.image('Pages', LEFT, PAGES_Y, LIST_W, END - PAGES_Y, color=(4, 6, 9, 152), depth=2)
    L.image('PageLine', LEFT, PAGES_Y, LIST_W, HAIR, color=RULE, depth=3)
    w = 136
    for i, label in enumerate(('PREV', 'NEXT')):
        b = L.rect('Pb%d' % i, LEFT + 10 + i * (LIST_W - 20 - w), PAGES_Y + 9, depth=6, _hov=0, _hw=w, _hh=42)
        b.image('Focus', 0, 5, w, 32, tex=art('index_tab'), color=SAGE, visible='_hov')
        ink = flag('_hov', STEEL, INK)
        b.image('Chevron', 18 + (w - 54) * i, 12, 18, 18, tex=art('tk_' + label.lower()), color=ink, depth=2)
        b.text('L', w / 2 + 11 - 22 * i, 17.5, label, font='B', justify=2, color=ink, zoom=66)
    L.text('Pg', LEFT + LIST_W / 2, PAGES_Y + 27, color=STEEL, justify=2, zoom=68)


def expansion(index):
    # Bottom-up construction keeps every reference backward. The last two slots, when unused, give the picture the
    # rest of its height (PIC_MIN .. PIC_MAX, 1044 x 348 whole).
    if index == 9:
        return 0
    # 0.32 (Claude): the formula starts with a copy - a trait formula that starts with <add> adds onto the
    # old value each time the game works it out again (the picture grew and smeared after a few clicks).
    ks = list(range(max(8, index + 1), 10))
    step = (PIC_MAX - PIC_MIN) / 2
    return X('<copy src="sibling(O%d)" trait="_has"/><eq>0</eq><mul>%g</mul>' % (ks[0], step)
             + ''.join('<add><copy src="sibling(O%d)" trait="_has"/><eq>0</eq><mul>%g</mul></add>' % (k, step)
                       for k in ks[1:]))


def shift(offset, scale=1, src='parent()'):
    return X('<copy src="%s" trait="_extra"/><mul>%g</mul><add>%g</add>' % (src, scale, offset))


def first(offset, scale=1):
    return shift(offset, scale, 'sibling(O0)')


def objectives(L):
    L.image('Detail', DETAIL, TOP, WIDTH, END - TOP, color=DARK)
    L.image('Terrain', DETAIL, OBJ_Y, WIDTH, END - OBJ_Y, tex=art('tk_relief'), depth=2)
    h = OBJ_H - 2
    for i in reversed(range(10)):
        o = L.rect('O%d' % i, DETAIL, OBJ_Y + OBJ_H * i, depth=6, visible=USED,
                   _has=0, _dn=0, _extra=expansion(i))
        o.image('Row', 0, shift(0), WIDTH, h, color=(68, 72, 73, 141))
        o.image('Shade', 0, shift(0), WIDTH, h, color=(9, 14, 16, 95), depth=2, visible='_dn')
        o.image('Line', 0, shift(0), WIDTH, HAIR, color=(205, 218, 219, 28), depth=3)
        o.image('Open', 22, shift(11), 20, 20, tex=art('tk_objective'), color=SAGE,
                depth=4, visible=X('<copy src="parent()" trait="_dn"/><eq>0</eq>'))
        o.image('Check', 21, shift(10), 22, 22, tex=art('tk_done'), color=ICE, depth=4, visible='_dn')
        o.text('T', 59, shift(17.5), color=flag('_dn', PAPER, MUTED), zoom=68, wrap=WIDTH - 80)

    band = L.rect('Heading', DETAIL, BAND_Y, depth=4, _extra=first(0))
    band.image('Band', 0, shift(0), WIDTH, BAND_H, color=(4, 6, 9, 184))
    band.image('ListIcon', 21, shift(12), 22, 22, tex=art('nav_tasks'), color=STEEL, depth=2)
    L.text('Ol', DETAIL + 59, first(BAND_Y + 19.5), font='B', color=STEEL, zoom=66)
    L.text('Om', DETAIL + 22, END - 35, color=MUTED, zoom=63)


def TM(axis, half):
    """a mini map thing's x / y inside Tw: its _x / _y (HUD units in the window, OVUM.dll writes them) - half its size"""
    return X('<copy src="me()" trait="_%s"/><sub>%g</sub>' % (axis, half))


def scene(L):
    # 0.54 (Bald 12-29: "just use the quest mini map, stylish", no photo): a dark cut-out of the world map with the
    # picked quest's target, the player and a dotted line; without a target only the contour lines.
    h = first(PIC_MIN)
    L.image('Tb', DETAIL, TOP, WIDTH, h, color=(11, 15, 15, 236), depth=2)
    w = L.window('Tw', DETAIL, TOP, WIDTH, h, depth=3, visible=X('<copy src="sibling(R0)" trait="_has"/>'),
                 _has=0, _sz=1500, _ox=0, _oy=0)
    HAS = X('<copy src="parent()" trait="_has"/>')
    w.image('Tm', X('<copy src="parent()" trait="_ox"/>'), X('<copy src="parent()" trait="_oy"/>'),
            X('<copy src="parent()" trait="_sz"/>'), X('<copy src="parent()" trait="_sz"/>'),
            color=(146, 172, 142), visible=HAS)
    # the picture's own left edge (a place at the west end of the world): faded, not a hard line. 0.54b (Claude): the
    # game's map pictures draw a frame and ticks in their outer 0.1 (the world is 0.1 .. 0.9), so the fade sits on the
    # world's west edge (_ox + 0.1015625 _sz) and Tf0 covers the frame left of it
    w.image('Tf0', X('<copy src="parent()" trait="_ox"/><sub>2</sub>'), 0,
            X('<copy src="parent()" trait="_sz"/><mul>0.1015625</mul><sub>6</sub>'), PIC_MAX,
            color=(11, 15, 15), depth=2, visible=HAS)
    w.image('Tf', X('<copy src="parent()" trait="_sz"/><mul>0.1015625</mul><add><copy src="parent()" trait="_ox"/></add>'
                    '<sub>10</sub>'), 0, 130, PIC_MAX, tex=art('tm_edge'), color=(11, 15, 15), depth=2, visible=HAS)
    # 0.55 (coordinator 12-29): the frame is on all four sides. East: Te fades from the world's east edge
    # (_ox + 0.8984375 _sz), Te0 covers the frame right of it; north Tu / Tu0 and south Tv / Tv0 the same way.
    # The frame line lies right on the world's edge (0.55 render): every fade is dark (0.98) there, 10 units past it
    SZ = '<copy src="parent()" trait="_sz"/>'
    OX = '<copy src="parent()" trait="_ox"/>'
    OY = '<copy src="parent()" trait="_oy"/>'
    w.image('Te0', X(SZ + '<mul>0.8984375</mul><add>' + OX + '</add><add>8</add>'), 0,
            X(SZ + '<mul>0.1015625</mul><sub>6</sub>'), PIC_MAX, color=(11, 15, 15), depth=2, visible=HAS)
    w.image('Te', X(SZ + '<mul>0.8984375</mul><add>' + OX + '</add><sub>120</sub>'), 0, 130, PIC_MAX,
            tex=art('tm_edge_e'), color=(11, 15, 15), depth=2, visible=HAS)
    w.image('Tu0', 0, X(OY + '<sub>2</sub>'), WIDTH, X(SZ + '<mul>0.1015625</mul><sub>6</sub>'),
            color=(11, 15, 15), depth=2, visible=HAS)
    w.image('Tu', 0, X(SZ + '<mul>0.1015625</mul><add>' + OY + '</add><sub>10</sub>'), WIDTH, 130,
            tex=art('tm_edge_n'), color=(11, 15, 15), depth=2, visible=HAS)
    w.image('Tv0', 0, X(SZ + '<mul>0.8984375</mul><add>' + OY + '</add><add>8</add>'), WIDTH,
            X(SZ + '<mul>0.1015625</mul><sub>6</sub>'), color=(11, 15, 15), depth=2, visible=HAS)
    w.image('Tv', 0, X(SZ + '<mul>0.8984375</mul><add>' + OY + '</add><sub>120</sub>'), WIDTH, 130,
            tex=art('tm_edge_s'), color=(11, 15, 15), depth=2, visible=HAS)
    # one contour plate, stronger when it stands alone
    # (0.55: they lie on the map picture and move with it - other place, other lines)
    w.image('Tc', X('<copy src="parent()" trait="_ox"/>'), X('<copy src="parent()" trait="_oy"/>'),
            X('<copy src="parent()" trait="_sz"/>'), X('<copy src="parent()" trait="_sz"/>'),
            tex=art('tm_terrain'), color=(196, 214, 196, 84), depth=2, visible=HAS)
    w.image('Tn0', 0, 0, WIDTH, PIC_MAX, tex=art('tm_contour'), color=(196, 214, 196, 140), depth=2,
            visible=X('<copy src="parent()" trait="_has"/><eq>0</eq>'))
    # shown when used AND a place is known: _has 0 on Tw hides them all
    SEEN = X('<copy src="me()" trait="_has"/><mul><copy src="parent()" trait="_has"/></mul>')
    g = w.rect('Tg', TM('x', 150), TM('y', 150), depth=3, visible=SEEN, _has=0, _x=0, _y=0)
    g.image('A', 0, 0, 300, 300, tex=art('tm_glow'), color=(255, 196, 92))
    w.image_repeat('Td', 48, TM('x', 2.5), TM('y', 2.5), 5, 5, tex=art('tm_dot'), color=(255, 214, 140, 235), depth=4,
                   visible=SEEN, batch=8, _has=0, _x=0, _y=0)
    # Tq0 = the nearest target (rings), Tq1 .. the others
    q = w.repeat('Tq', 8, TM('x', 13), TM('y', 13), depth=6, visible=SEEN, _has=0, _x=0, _y=0, _main=0)
    q.image('Ring', -27, -27, 80, 80, tex=art('tm_rings'), color=(255, 196, 92), visible='_main')
    q.image('A', 0, 0, 26, 26, tex=art('mp_quest'), depth=2)
    # the player; _edge 1 = outside the cut-out, held at its edge: smaller and dimmer
    y = w.rect('Ty', TM('x', 11), TM('y', 11), depth=8, visible=SEEN, _has=0, _x=0, _y=0, _edge=0, _rz=0.0001)
    y.image('A', -7, -7, 36, 36, tex=art('mp_arrow'), rotateangle=X('<copy src="parent()" trait="_rz"/>'),
            rotateaxisx=18, rotateaxisy=18, visible=X('<copy src="parent()" trait="_edge"/><eq>0</eq>'))
    y.image('E', -1, -1, 24, 24, tex=art('mp_arrow'), color=(255, 255, 255, 190), visible='_edge',
            rotateangle=X('<copy src="parent()" trait="_rz"/>'), rotateaxisx=12, rotateaxisy=12)
    L.image('Shade', DETAIL, TOP, WIDTH, h, tex=art('tm_shade'), depth=12)
    # corner marks at the right edge
    c = (214, 220, 190, 210)
    for n, (dy, up) in enumerate(((7, 0), (PIC_MIN - 7 - 1.4, 16))):
        y0 = TOP + dy if n == 0 else first(TOP + dy)
        L.image('Ch%d' % n, EDGE - 7 - 17, y0, 17, 1.4, color=c, depth=13)
        L.image('Cv%d' % n, EDGE - 7 - 1.4, y0 if n == 0 else first(TOP + dy - up), 1.4, 17.4, color=c, depth=13)

    # the words: state, name, then distance + direction and the place (or the "no place" line). _nl 1 = the name takes
    # a second line (written with the values): the block opens by 16 up and 16 down
    def at(offset, way):
        return X('<copy src="sibling(O0)" trait="_extra"/><mul>.5</mul><add>%g</add>'
                 '<add><copy src="sibling(State)" trait="_nl"/><mul>%d</mul></add>' % (TOP + offset, way))
    emblem = L.rect('State', DETAIL + 30, TOP + 70, depth=14, _nl=0, _extra=first(0),
                    visible=X('<copy src="sibling(R0)" trait="_has"/>'))
    emblem.image('Flag', 0, X('<copy src="parent()" trait="_extra"/><mul>.5</mul>'
                              '<add><copy src="parent()" trait="_nl"/><mul>-16</mul></add>'),
                 24, 24, tex=art('tk_flag'), color=SAGE)
    L.text('St', DETAIL + 64, at(78.5, -16), font='B', zoom=68, color=SAGE)
    L.text('Nm', DETAIL + 31, at(108, -16), font='B', zoom=128, wrap=445, color=(243, 241, 227))
    L.text('Tk', DETAIL + 64, at(151, 16), font='B', zoom=78, color=AMBER)
    L.image('Tdi', DETAIL + 31, at(149, 16), 18, 18, tex=art('mp_quest'), depth=14,
            visible=X('<copy src="sibling(Tw)" trait="_has"/>'))
    L.text('Tp', DETAIL + 64, at(174, 16), zoom=66, color=STEEL)
    L.text('Tx', DETAIL + 31, at(151, 16), zoom=66, color=MUTED)


def tracking(L):
    w = 290
    b = L.rect('Bt', EDGE - 12 - w, END - 55, depth=6, _on=0, _hov=0, _has=0, _hw=w, _hh=46,
               visible=X('<copy src="me()" trait="_on"/>'))
    b.image('Plate', 0, 0, w, 46, tex=art('index_tab'), color=flag('_has', SAGE, STEEL))
    b.image('Hot', 0, 0, w, 46, tex=art('index_tab'), color=(245, 244, 222), depth=2, visible='_hov')
    b.image('Sight', 16, 11, 24, 24, tex=art('tk_track'), color=INK, depth=3)
    b.text('L', w / 2 + 11, 19.5, font='B', justify=2, zoom=70, color=INK)


def build():
    L = Look('tasks')
    journal(L)
    objectives(L)
    scene(L)
    tracking(L)
    return L
