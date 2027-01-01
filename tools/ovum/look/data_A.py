"""O.V.U.M. DATA page - look A.  THIS IS A LOOK FILE (layout, colours, fonts, pictures).

0.57 (Bald 12-29 "we got 5 page missing"): the page tab DATA holds the stock Pip-Boy's NOTES, CHALLENGES and RADIO as
three sub-tabs. This file is only the rail with the sub-tabs; the views are look files of their own, built the first time
they show: notes_A.py (P/D/Nt), challenges_A.py (P/D/Cg), radio_A.py (P/D/Rd).
Run `python3 make.py` after editing (then `python3 check.py` and `python3 preview.py --page notes`). API: looklib.py's top.
The page is 1706 x 960 HUD units = the whole 16:9 screen, tiles at 0, 0 in the panel. Free area x 24 .. 1682, y 52 .. 888.

CONTRACT (check.py enforces it) - the game's scripts write into these tiles:
  Ds0..Ds2 rect  sub-tabs NOTES / CHALLENGES / RADIO: traits _act (shown), _hov, _hw _hh = click area from x / y
  Dn       text  the right side of the rail: "35 NOTES    4 NEW", "12 OF 154 DONE", "3 STATIONS"
The rail ends at y 98; the views start at y 106.
"""
from looklib import Look, X

OV = 'FORESKIN\\Addons\\OVUM\\'
STEEL = (204, 214, 218)
INK = (25, 28, 24)
RULE = (197, 208, 211, 43)
HAIR = 2 / 3
LEFT, EDGE, TOP, RAIL = 24, 1682, 52, 46
TABS = (('NOTES', 'dt_note', 172), ('CHALLENGES', 'dt_chal', 214), ('RADIO', 'dt_radio', 172))


def flag(trait, off, on):
    return X(''.join('<%s><copy src="parent()" trait="%s"/><mul>%d</mul><add>%d</add></%s>' % (ch, trait, b - a, a, ch)
                     for ch, a, b in zip(('red', 'green', 'blue'), off, on)) + '<alpha>255</alpha>')


def build():
    L = Look('data')
    L.image('Rail', LEFT, TOP, EDGE - LEFT, RAIL, color=(6, 8, 10, 124), depth=2)
    L.image('RailLine', LEFT, TOP + RAIL - HAIR, EDGE - LEFT, HAIR, color=RULE, depth=3)
    x = LEFT + 10
    for i, (label, icon, w) in enumerate(TABS):
        t = L.rect('Ds%d' % i, x, TOP, depth=6, _act=int(i == 0), _hov=0, _hw=w, _hh=RAIL)
        t.image('Hot', 0, 6, w, 34, tex=OV + 'index_tab.dds', color=(113, 122, 103, 154), visible='_hov')
        t.image('Active', 0, 6, w, 34, tex=OV + 'index_tab.dds', color=(215, 218, 191), depth=2, visible='_act')
        ink = flag('_act', STEEL, INK)
        t.image('Symbol', 18, 13, 20, 20, tex=OV + icon + '.dds', color=ink, depth=3)
        t.text('L', w / 2 + 13, 19.5, label, font='B', zoom=70, justify=2, color=ink)
        x += w + 8
    L.text('Dn', EDGE - 16, TOP + 20, zoom=62, justify=4, color=STEEL)
    return L
