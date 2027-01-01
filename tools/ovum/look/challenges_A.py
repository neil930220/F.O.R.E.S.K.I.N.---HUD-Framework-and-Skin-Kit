"""O.V.U.M. DATA / CHALLENGES - look A.  THIS IS A LOOK FILE (layout, colours, fonts, pictures).

0.57: the stock Pip-Boy's challenges as cards, eighteen on a page: a picture, what to do, how far. The stars the game
writes behind some names (* / ** / *** = 250 / 500 / 1000 XP) are drawn as stars.
Tiles under P/D/Cg (0, 0 = the panel's top left). API: looklib.py's top.

CONTRACT (check.py enforces it) - the game's scripts / OVUM.dll write into these tiles:
  Cf0..Cf3 rect  filters ALL / KILL / DAMAGE / OTHER (the stock pages): traits _act _hov, _hw _hh = click area
  Cs0 Cs1  rect  switches NEAREST FIRST / HIDE DONE: traits _act _hov _hw _hh
  A0..A5 B0..B5 C0..C5  rect  challenge cards, the three columns (reading order A0 B0 C0 A1 B1 ..): traits _has (used -
                 keep visible=USED), _hov, _dn (done), _nw (nothing done yet), _fr (0..1 how far), _st (0..3 stars),
                 _hw _hh. Children I image (the picture the game has for the challenge at run time, else the one of its
                 kind: ch_kill ch_hit ch_damage ch_place ch_use ch_get ch_count ch_craft nav_skills dt_chal; fitted into
                 _ix _iy _iw _ih), N (name, without the stars behind it) D (what to do) V ("12 / 50") text.
                 _tw = the room for the name with its stars (9 + 15 a star): a longer name is cut to fit, with "..."
  Pb0 Pb1  rect  PREV / NEXT: _hov _hw _hh.   Pg text "1 / 12".
"""
from looklib import Look, X
from notes_A import (art, flag, chips, pager, PAPER, STEEL, MUTED, INK, SAGE, RULE, HAIR, TOP, END, LEFT, EDGE, USED)

FULL = EDGE - LEFT                          # 1658
BAND = 40
COLS, LINES, GAP_X, GAP_Y = 3, 6, 10, 6
CARD_W = (FULL - (COLS - 1) * GAP_X) / COLS             # 546
GRID_Y = TOP + BAND + 8                                 # 154
PAGES_H = 58
CARD_H = (END - PAGES_H - 6 - GRID_Y - (LINES - 1) * GAP_Y) / LINES      # 106.7 = 160 px
TEXT_X = 100
ROOM = CARD_W - TEXT_X - 16                 # 430
BAR_W = ROOM - 124                          # the number stands behind the bar ("18,400 / 25,000" is 108 units)
GOLD = (226, 199, 128)


def tone(rest, done, fresh):
    """rest, done (_dn 1), nothing done yet (_nw 1)"""
    return X(''.join('<%s><copy src="parent()" trait="_dn"/><mul>%d</mul><add><copy src="parent()" trait="_nw"/>'
                     '<mul>%d</mul></add><add>%d</add></%s>' % (ch, d - r, f - r, r, ch)
                     for ch, r, d, f in zip(('red', 'green', 'blue'), rest, done, fresh)) + '<alpha>255</alpha>')


def band(L):
    L.image('Band', LEFT, TOP, FULL, BAND, color=(5, 7, 9, 150), depth=2)
    L.image('BandLine', LEFT, TOP + BAND - HAIR, FULL, HAIR, color=RULE, depth=3)
    chips(L, 'Cf', ('ALL', 'KILL', 'DAMAGE', 'OTHER'), LEFT, TOP, 150, BAND)
    w = 206
    for i, label in enumerate(('NEAREST FIRST', 'HIDE DONE')):
        c = L.rect('Cs%d' % i, EDGE - (2 - i) * w, TOP, depth=6, _act=int(i == 0), _hov=0, _hw=w, _hh=BAND)
        c.image('Hot', 0, 0, w, BAND, color=(192, 206, 214, 30), visible='_hov')
        c.image('Box', 20, 13, 14, 14, color=(150, 160, 160, 255), depth=2)
        c.image('Hole', 21.4, 14.4, 11.2, 11.2, color=(14, 17, 19, 255), depth=3)
        c.image('Tick', 23.4, 16.4, 7.2, 7.2, color=SAGE, depth=4, visible='_act')
        c.text('L', 45, BAND / 2 - 3.3, label, zoom=62, color=flag('_act', STEEL, PAPER))


def cards(L):
    for col in range(COLS):
        c = L.repeat('ABC'[col], LINES, LEFT + col * (CARD_W + GAP_X), GRID_Y, dy=CARD_H + GAP_Y, depth=6, visible=USED,
                     _has=0, _hov=0, _dn=0, _nw=0, _fr=0, _st=0, _ix=14, _iy=(CARD_H - 72) / 2, _iw=72, _ih=72,
                     _tw=ROOM, _hw=CARD_W, _hh=CARD_H)
        c.image('Base', 0, 0, CARD_W, CARD_H, color=(8, 11, 13, 158))
        c.image('Won', 0, 0, CARD_W, CARD_H, color=(203, 211, 168, 22), depth=2, visible='_dn')
        c.image('Hot', 0, 0, CARD_W, CARD_H, color=(190, 202, 201, 34), depth=2, visible='_hov')
        c.image('Top', 0, 0, CARD_W, HAIR, color=(214, 222, 224, 46), depth=3)
        c.image('Well', 0, 0, 86, CARD_H, color=(0, 0, 0, 74), depth=3)
        c.image('I', 14, (CARD_H - 72) / 2, 72, 72, tex='FORESKIN\\Prompt\\none.dds', color=tone(PAPER, SAGE, (142, 150, 150)),
                depth=4)
        c.text('N', TEXT_X, 17, font='B', zoom=72, color=tone((243, 241, 227), SAGE, (196, 203, 204)))
        for k in range(3):
            c.image('S%d' % k, X('<copy src="sibling(N)" trait="width"/><add>%d</add>' % (TEXT_X + 9 + 15 * k)), 14, 13, 13,
                    tex=art('ch_star'), color=tone(GOLD, SAGE, (176, 158, 112)), depth=4,
                    visible=X('<copy src="parent()" trait="_st"/><gt>%d</gt>' % k))
        c.text('V', CARD_W - 16, CARD_H - 18.2, justify=4, zoom=60, color=tone(PAPER, SAGE, MUTED))
        c.text('D', TEXT_X, 41, zoom=58, wrap=ROOM, color=(176, 185, 186))
        c.image('Track', TEXT_X, CARD_H - 16.7, BAR_W, 3.4, color=(90, 97, 98, 130), depth=3)
        c.image('Fill', TEXT_X, CARD_H - 16.7, X('<copy src="parent()" trait="_fr"/><mul>%g</mul>' % BAR_W), 3.4,
                color=tone(GOLD, SAGE, GOLD), depth=4)


def build():
    L = Look('challenges')
    band(L)
    cards(L)
    pager(L, LEFT, END - PAGES_H, FULL, PAGES_H)
    return L
