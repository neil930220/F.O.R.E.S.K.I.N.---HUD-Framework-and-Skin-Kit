"""O.V.U.M. OVERALL / REPUTATION - look A.  THIS IS A LOOK FILE (layout, colours, fonts, pictures).

0.57: the stock Pip-Boy's reputations as cards: the faction's picture, its name, the title you have there, and the two
sides of it, FAME and INFAMY, with the game's own steps marked (15 % and 50 %).
Tiles under P/O/Rp (0, 0 = the panel's top left), shown as OVERALL's sub-tab REPUTATION. API: looklib.py's top.

CONTRACT (check.py enforces it) - the game's scripts / OVUM.dll write into these tiles:
  A0..A5 B0..B5  rect  reputation cards, the two columns (reading order A0 B0 A1 B1 ..): traits _has (used - keep visible=USED), _hov,
                 _good _bad (the title's mood: liked / hated, both 0 = neutral or mixed), _fm _in (0..1 fame / infamy),
                 _ix _iy _iw _ih = the picture's box, _hw _hh. Children I image, N (name) T (title) Vf Vi (numbers) text
  Rs       rect  scroll bar (more than 12): _on _hov _ty _th, _hw _hh. Child Th image = the thumb.
  Rz       text  what stands there while nobody knows you (a space else)
"""
from looklib import Look, X

OV = 'FORESKIN\\Addons\\OVUM\\'
PAPER = (231, 231, 217)
SILVER = (213, 220, 222)
MUTED = (150, 158, 156)
FAME, INFAMY = (150, 196, 158), (212, 98, 74)
HAIR = 2 / 3
X0, EDGE, TOP, END = 634, 1682, 98, 888
BAR = 18                                    # the scroll bar's column at the right
WIDTH = EDGE - X0 - BAR                     # 1030
COLS, LINES, GAP_X, GAP_Y = 2, 6, 10, 6
Y0 = TOP + 8                                # 106
CARD_W = (WIDTH - GAP_X) / COLS             # 510
CARD_H = (END - Y0 - (LINES - 1) * GAP_Y) / LINES       # 125.3
PIC = 100
TX = 142
BAR_W = CARD_W - TX - 112                   # 256: the number stands beside it
USED = X('<copy src="me()" trait="_has"/>')
SHOWN = X('<copy src="me()" trait="_on"/>')


def mood():
    """neutral / mixed = SILVER, liked = FAME, hated = INFAMY"""
    return X(''.join('<%s><copy src="parent()" trait="_good"/><mul>%d</mul><add><copy src="parent()" trait="_bad"/>'
                     '<mul>%d</mul></add><add>%d</add></%s>' % (ch, g - n, b - n, n, ch)
                     for ch, n, g, b in zip(('red', 'green', 'blue'), SILVER, (170, 214, 172), (232, 120, 92))) +
             '<alpha>255</alpha>')


def build():
    L = Look('reputation')
    for col in range(COLS):
        c = L.repeat('AB'[col], LINES, X0 + col * (CARD_W + GAP_X), Y0, dy=CARD_H + GAP_Y, depth=6, visible=USED,
                     _has=0, _hov=0, _good=0, _bad=0, _fm=0, _in=0, _ix=14, _iy=(CARD_H - PIC) / 2, _iw=PIC, _ih=PIC,
                     _hw=CARD_W, _hh=CARD_H)
        c.image('Base', 0, 0, CARD_W, CARD_H, color=(7, 10, 12, 150))
        c.image('Hot', 0, 0, CARD_W, CARD_H, color=(190, 202, 201, 26), depth=2, visible='_hov')
        c.image('Top', 0, 0, CARD_W, HAIR, color=(214, 222, 224, 46), depth=3)
        c.image('Well', 0, 0, PIC + 28, CARD_H, color=(0, 0, 0, 78), depth=3)
        c.image('I', 14, (CARD_H - PIC) / 2, PIC, PIC, tex='FORESKIN\\Prompt\\none.dds', color=PAPER, depth=4)
        c.text('N', TX, 22, font='B', zoom=88, color=(243, 241, 227))
        c.text('T', TX, 47, font='B', zoom=68, color=mood())
        for k, (key, val, tr, tint, y) in enumerate((('FAME', 'Vf', '_fm', FAME, 78), ('INFAMY', 'Vi', '_in', INFAMY, 101))):
            c.text('K%d' % k, TX, y, key, zoom=54, color=MUTED)
            c.image('Track%d' % k, TX + 56, y + .5, BAR_W, 5, color=(92, 99, 100, 120), depth=3)
            c.image('Fill%d' % k, TX + 56, y + .5, X('<copy src="parent()" trait="%s"/><mul>%g</mul>' % (tr, BAR_W)), 5,
                    color=tint, depth=4)
            for m, at in enumerate((.15, .5)):      # the game's steps
                c.image('M%d%d' % (k, m), TX + 56 + BAR_W * at - .7, y - 2, 1.4, 10, color=(222, 226, 220, 150), depth=5)
            c.text(val, CARD_W - 12, y, justify=4, zoom=56, color=SILVER)
    s = L.rect('Rs', EDGE - BAR, Y0, depth=6, visible=SHOWN, _on=0, _hov=0, _ty=0, _th=END - Y0, _hw=BAR, _hh=END - Y0)
    s.image('Track', 8, 0, 2, END - Y0, color=(150, 160, 162, 60))
    s.image('Th', 6, X('<copy src="parent()" trait="_ty"/>'), 6, X('<copy src="parent()" trait="_th"/>'),
            color=(201, 207, 202, 200), depth=2)
    s.image('ThH', 5, X('<copy src="parent()" trait="_ty"/>'), 8, X('<copy src="parent()" trait="_th"/>'),
            color=(243, 243, 232), depth=3, visible='_hov')
    L.text('Rz', X0 + WIDTH / 2, (Y0 + END) / 2, justify=2, zoom=78, color=MUTED)
    return L
