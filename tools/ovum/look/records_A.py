"""O.V.U.M. OVERALL / RECORDS - look A.  THIS IS A LOOK FILE (layout, colours, fonts, pictures).

0.57: the stock Pip-Boy's GENERAL page: the karma picture with its title, and all 43 counters, sorted into groups, and
the counters mods add (JohnnyGuitar NVSE's extra misc stats). A counter that is still 0 is dim. Tiles under P/O/Rc (0, 0 = the panel's top left), shown as OVERALL's sub-tab RECORDS.
API: looklib.py's top.

CONTRACT (check.py enforces it) - the game's scripts write into these tiles:
  Ki   image  the game's karma picture (Vault Boy, white lines): page traits _iw _ih = its size (the script fits it into
              Kb's box _bw x _bh), its middle stays where it is.     Kb  rect  that box
  Kt   text   the title the game gives ("Fat Cat")      Ks  text  "VERY EVIL"     Kv  text  the karma number
  Kn   rect   the pointer on the scale: trait _fx (0..1; 0 = -1000, 1 = +1000)
  R0..R42 rect  one row for each of the game's 43 counters, R<n> = counter n (GetPCMiscStat's order, sMiscStat<n>):
              trait _z (1 = the counter is 0: dim). Children K (name) V (number) text
  Xt   rect   the heading MORE COUNTERS: traits _has (keep visible=USED), _n (how many rows are used: its plate's height)
  X0..X4 rect rows for counters of mods, those above 0 first: traits _has (used - keep visible=USED) _z. Children K V text
"""
from looklib import Look, X

OV = 'FORESKIN\\Addons\\OVUM\\'
PAPER = (231, 231, 217)
SILVER = (213, 220, 222)
SAGE = (199, 204, 165)
MUTED = (150, 158, 156)
HAIR = 2 / 3
X0, EDGE, TOP, END = 634, 1682, 98, 888
WIDTH = EDGE - X0                           # 1048
BAND_H = 150
TABLE = TOP + BAND_H + 10                   # 258
COLS, GAP, ROW = 3, 12, 88 / 3               # 44 px
COL_W = (WIDTH - (COLS - 1) * GAP) / COLS   # 341.3
SPLIT = 14                                  # between the two groups of a column
# column: ((heading, picture, counters), ...) - the counters by the game's own number
GROUPS = (
    (('JOURNEY', 'stat_places', (0, 1, 27, 15, 23)),
     ('KILLS', 'ch_kill', (35, 2, 3, 22, 29, 36, 30, 20, 21, 25, 28))),
    (('PEOPLE AND CRIME', 'sec_people', (12, 31, 39, 13, 14, 4, 5)),
     ('CASINO', 'sec_cards', (37, 38, 41, 40, 42))),
    (('WORKBENCH', 'ch_craft', (32, 17, 33, 34, 11)),
     ('BODY', 'sec_health', (6, 16, 26, 18, 19, 7, 8, 9, 10, 24))),
)
MORE = 5                                    # rows for the counters of mods, under the middle column
USED = X('<copy src="me()" trait="_has"/>')
SCALE_X, SCALE_W, SCALE_Y = 180, 836, TOP + 108


def karma(L):
    L.image('Band', X0, TOP, WIDTH, BAND_H, color=(6, 8, 10, 132))
    L.image('BandLine', X0, TOP + BAND_H - HAIR, WIDTH, HAIR, color=(197, 208, 211, 43), depth=2)
    L.image('Well', X0, TOP, BAND_H, BAND_H, color=(0, 0, 0, 82), depth=2)
    cx, cy = X0 + BAND_H / 2, TOP + BAND_H / 2
    L.rect('Kb', cx, cy, _bw=BAND_H - 16, _bh=BAND_H - 16)
    L.image('Ki', X('<copy src="parent()" trait="_iw"/><mul>-0.5</mul><add>%g</add>' % cx),
            X('<copy src="parent()" trait="_ih"/><mul>-0.5</mul><add>%g</add>' % cy),
            X('<copy src="parent()" trait="_iw"/>'), X('<copy src="parent()" trait="_ih"/>'),
            tex='FORESKIN\\Prompt\\none.dds', color=PAPER, depth=4)
    x = X0 + SCALE_X
    L.text('Ks', x, TOP + 22, font='B', zoom=66, color=SAGE)
    L.text('Kt', x, TOP + 55, font='B', zoom=136, color=(243, 241, 227))
    L.text('Kh', x + SCALE_W, TOP + 22, 'KARMA', font='B', zoom=58, justify=4, color=MUTED)
    L.text('Kv', x + SCALE_W, TOP + 55, zoom=120, justify=4, color=PAPER)
    L.image('Scale', x, SCALE_Y, SCALE_W, 9, tex=OV + 'kr_scale.dds', depth=3)
    k = L.rect('Kn', X('<copy src="me()" trait="_fx"/><mul>%g</mul><add>%g</add>' % (SCALE_W, x)), SCALE_Y, depth=6, _fx=.5)
    k.image('P', -8, -16, 16, 16, tex=OV + 'dt_point.dds', color=PAPER)
    k.image('Pl', -1, -2, 2, 13, color=(12, 14, 14), depth=2)
    for i, (at, label) in enumerate(((.0625, 'VERY EVIL'), (.25, 'EVIL'), (.5, 'NEUTRAL'), (.75, 'GOOD'), (.9375, 'VERY GOOD'))):
        L.text('Kl%d' % i, x + SCALE_W * at, SCALE_Y + 24, label, justify=2, zoom=52, color=MUTED)


def ink(z, on):
    return X(''.join('<%s><copy src="parent()" trait="_z"/><mul>%d</mul><add>%d</add></%s>' % (ch, b - a, a, ch)
                     for ch, a, b in zip(('red', 'green', 'blue'), on, z)) + '<alpha>255</alpha>')


def group(L, n, x, y, title, pic, lines=0, visible=None):
    """a group's plate and heading (as tiles of their own, or in a rect that hides them all)"""
    t, high = L, (lines + 1) * ROW
    if visible is not None:
        t, x, y = L.rect('Xt', x, y, visible=visible, _has=0, _n=0), 0, 0
        high = X('<copy src="parent()" trait="_n"/><mul>%g</mul><add>%g</add>' % (ROW, ROW))
    t.image('Tb%d' % n, x, y, COL_W, high, color=(6, 8, 10, 112))
    t.image('Th%d' % n, x, y, COL_W, ROW, color=(3, 5, 6, 156), depth=2)
    t.image('Tp%d' % n, x + 11, y + (ROW - 19) / 2, 19, 19, tex=OV + pic + '.dds', color=SAGE, depth=3)
    t.text('Tt%d' % n, x + 40, y + ROW / 2 - 3.4, title, font='B', zoom=66, color=PAPER)


def line(L, name, x, y, **traits):
    r = L.rect(name, x, y, depth=4, _z=0, **traits)
    r.image('U', 0, ROW - HAIR, COL_W, HAIR, color=(206, 211, 199, 26))
    r.text('K', 14, ROW / 2 - 3.4, zoom=64, color=ink((124, 132, 131), (214, 217, 208)))
    r.text('V', COL_W - 14, ROW / 2 - 3.4, justify=4, zoom=68, color=ink((104, 111, 110), (243, 241, 227)))


def table(L):
    n = 0
    for c, groups in enumerate(GROUPS):
        x, y = X0 + c * (COL_W + GAP), TABLE
        for title, pic, counters in groups:
            group(L, n, x, y, title, pic, len(counters))
            for i, stat in enumerate(counters):
                line(L, 'R%d' % stat, x, y + (i + 1) * ROW)
            y += (len(counters) + 1) * ROW + SPLIT
            n += 1
        if c == 1:
            group(L, n, x, y, 'MORE COUNTERS', 'ch_count', visible=USED)
            for i in range(MORE):
                line(L, 'X%d' % i, x, y + (i + 1) * ROW, visible=USED, _has=0)
            n += 1


def build():
    L = Look('records')
    karma(L)
    table(L)
    return L
