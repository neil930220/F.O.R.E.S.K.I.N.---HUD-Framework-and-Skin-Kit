"""O.V.U.M. DATA / RADIO - look A.  THIS IS A LOOK FILE (layout, colours, fonts, pictures).

0.57: the stock Pip-Boy's radio: the stations left, the receiver right (a scope whose waves roll while a station plays,
a flat line when the radio is off, the signal, a tuning scale with a mark for each station).
Tiles under P/D/Rd (0, 0 = the panel's top left). API: looklib.py's top.

CONTRACT (check.py enforces it) - the game's scripts / OVUM.dll write into these tiles:
  R0..R11  rect  station rows: traits _has (used - keep visible=USED), _hov, _sel (picked), _ply (plays now), _far (known,
                 but out of range here), _hw _hh. Children N (name) S ("ON AIR" / "OUT OF RANGE" / a space) text.
                 One column, the same distance apart (L.repeat).
  Hs       rect  heading: traits _has, _ply. Children Nm (the station) St ("ON AIR", "OFF", "OUT OF RANGE") text
  Bt       rect  TUNE IN / TURN OFF: traits _on (shown) _hov _ply, _hw _hh. Child L text.
  Wv       window  the scope: traits _wa _wb (how far the two waves have rolled, 0 .. _ww), _ww (one wave's width),
                 _am (0..1 how high, 0 = a flat line)
  Sg       rect  signal 0 .. 1: trait _fr. Child V text ("84 %", a space when off)
  Dm0..Dm11 rect the stations on the tuning scale: traits _has _fx (0..1 the place) _sel _ply, _lb (its name shows: all
                 while there are five or fewer stations, else the picked and the playing one). Child N text (name)
  Nd       image the needle, at the page's trait _nx (0..1)
"""
from looklib import Look, X
from notes_A import (art, flag, OV, PAPER, STEEL, MUTED, INK, SAGE, AMBER, RULE, DARK, HAIR, TOP, END, LEFT, EDGE, USED,
                     LIST_W, DETAIL, WIDTH, HEAD_H, SHEET_Y, SHOWN)

BAND, ROWS, ROW_H = 40, 12, 184 / 3          # 92 px
WAVE = (170, 232, 205)
SCOPE_H = 480
DIAL_Y = SHEET_Y + SCOPE_H + 6              # 690
DIAL_X, DIAL_W = 40, WIDTH - 80             # in the dial strip


def stations(L):
    L.image('Journal', LEFT, TOP, LIST_W, END - TOP, color=DARK)
    L.image('ListBand', LEFT, TOP, LIST_W, BAND, color=(5, 7, 9, 139), depth=2)
    L.image('ListLine', LEFT, TOP + BAND - HAIR, LIST_W, HAIR, color=RULE, depth=3)
    L.text('ListT', LEFT + 16, TOP + BAND / 2 - 3.3, 'STATIONS', font='B', zoom=62, color=STEEL)
    r = L.repeat('R', ROWS, LEFT, TOP + BAND, dy=ROW_H, depth=6, visible=USED,
                 _has=0, _hov=0, _sel=0, _ply=0, _far=0, _hw=LIST_W, _hh=ROW_H)
    ink = X(''.join('<%s><copy src="parent()" trait="_far"/><mul>%d</mul><add><copy src="parent()" trait="_sel"/>'
                    '<mul>%d</mul></add><add>%d</add></%s>' % (ch, m - p, i - p, p, ch)
                    for ch, p, m, i in zip(('red', 'green', 'blue'), PAPER, (112, 121, 122), INK)) + '<alpha>255</alpha>')
    r.image('Base', 0, 0, LIST_W, ROW_H, color=(25, 27, 28, 115))
    r.image('Hot', 0, 0, LIST_W, ROW_H, color=(190, 202, 201, 44), visible='_hov', depth=2)
    r.image('Selected', 0, 0, LIST_W, ROW_H, tex=art('tk_strip'), visible='_sel', depth=3)
    r.image('Line', 0, ROW_H - HAIR, LIST_W, HAIR, color=RULE, depth=4)
    r.image('Ic', 18, 15.5, 30, 30, tex=art('dt_radio'), color=ink, depth=5)
    r.text('N', 64, ROW_H / 2 - 3.8, color=ink, zoom=78)
    r.image('Dot', LIST_W - 118, ROW_H / 2 - 4.5, 9, 9, tex=art('dt_dot'), color=flag('_sel', AMBER, (176, 84, 32)), depth=5,
            visible='_ply')
    r.text('S', LIST_W - 18, ROW_H / 2 - 3.3, justify=4, zoom=62, color=flag('_sel', STEEL, INK))


def heading(L):
    L.image('Band', DETAIL, TOP, WIDTH, HEAD_H, color=(4, 6, 9, 184), depth=2)
    L.image('BandLine', DETAIL, TOP + HEAD_H - HAIR, WIDTH, HAIR, color=RULE, depth=3)
    h = L.rect('Hs', DETAIL, TOP, depth=6, visible=USED, _has=0, _ply=0)
    h.image('Ic', 24, 22, 48, 48, tex=art('dt_radio'), color=flag('_ply', STEEL, SAGE), depth=2)
    h.text('St', 94, 25, font='B', zoom=62, color=flag('_ply', STEEL, SAGE))
    h.text('Nm', 94, 55, font='B', zoom=112, color=(243, 241, 227))
    b = L.rect('Bt', EDGE - 22 - 196, TOP + 23, depth=6, _on=0, _hov=0, _ply=0, _hw=196, _hh=46, visible=SHOWN)
    b.image('Plate', 0, 0, 196, 46, tex=art('index_tab'), color=flag('_ply', SAGE, AMBER))
    b.image('Hot', 0, 0, 196, 46, tex=art('index_tab'), color=(245, 244, 222), depth=2, visible='_hov')
    off = X('<copy src="parent()" trait="_ply"/><eq>0</eq>')
    b.image('Go', 24, 13, 20, 20, tex=art('dt_play'), color=INK, depth=3, visible=off)
    b.image('Halt', 24, 13, 20, 20, tex=art('dt_stop'), color=INK, depth=3, visible='_ply')
    b.text('L', 112, 19.4, font='B', justify=2, zoom=70, color=INK)


def scope(L):
    L.image('Frame', DETAIL, SHEET_Y, WIDTH, SCOPE_H, color=(3, 5, 6, 210))
    x, y, w, h = DETAIL + 12, SHEET_Y + 12, WIDTH - 24, SCOPE_H - 24         # 1020 x 456
    L.image('Glass', x, y, w, h, tex=art('rd_screen'), depth=2)
    v = L.window('Wv', x, y, w, h, depth=5, _wa=0, _wb=0, _ww=w, _am=0)
    # two waves, each drawn twice side by side so it rolls on without an end; how high = _am (never quite 0: the line)
    for name, tr, k, tint, d in (('B', '_wb', .62, (*WAVE, 92), 1), ('A', '_wa', .86, (*WAVE, 235), 2)):
        high = '<copy src="parent()" trait="_am"/><mul>%g</mul><add>3</add>' % (h * k)
        for j in range(2):
            v.image('%s%d' % (name, j), X('<copy src="parent()" trait="%s"/><mul>-1</mul><add>%g</add>' % (tr, w * j)),
                    X('<copy src="parent()" trait="_am"/><mul>%g</mul><add>%g</add>' % (-h * k / 2, h / 2 - 1.5)),
                    w, X(high), tex=art('rd_wave_' + name.lower()), color=tint, depth=d)
    # the radio is off (_am 0): a plain line
    v.image('Ln', 0, h / 2 - 1, w, 2, color=(*WAVE, 190), depth=2, visible=X('<copy src="parent()" trait="_am"/><lt>0.02</lt>'))
    s = L.rect('Sg', x + w - 236, y + 16, depth=8, _fr=0)
    s.text('K', 0, 4, 'SIGNAL', font='B', zoom=56, color=(*WAVE, 220))
    s.text('V', 218, 4, justify=4, zoom=60, color=WAVE)
    s.image('Track', 0, 22, 218, 5, color=(120, 170, 150, 70))
    s.image('Fill', 0, 22, X('<copy src="parent()" trait="_fr"/><mul>218</mul>'), 5, color=(*WAVE, 230), depth=2)


def dial(L):
    h = END - DIAL_Y                        # 198
    L.image('Dial', DETAIL, DIAL_Y, WIDTH, h, color=(4, 6, 9, 172))
    L.image('DialLine', DETAIL, DIAL_Y, WIDTH, HAIR, color=RULE, depth=2)
    x = DETAIL + DIAL_X
    L.image('Strip', x - 16, DIAL_Y + 76, DIAL_W + 32, 74, tex=art('rd_dial'), depth=2)
    m = L.repeat('Dm', 12, X('<copy src="me()" trait="_fx"/><mul>%g</mul><add>%g</add>' % (DIAL_W, x)), DIAL_Y + 76, depth=6,
                 visible=USED, _has=0, _fx=0, _sel=0, _ply=0, _lb=1)
    m.image('Mark', -1, 2, 2, 70, color=(150, 52, 30, 190), depth=1)
    m.text('N', 0, -20, justify=2, zoom=56, color=flag('_sel', STEEL, SAGE), visible='_lb')
    at = lambda dx: X('<copy src="parent()" trait="_nx"/><mul>%g</mul><add>%g</add>' % (DIAL_W, x + dx))
    L.image('NdS', at(1), DIAL_Y + 78, 3, 70, color=(30, 18, 10, 90), depth=8)
    L.image('Nd', at(-1.5), DIAL_Y + 72, 3, 88, color=(206, 58, 32, 255), depth=9)
    L.image('NdF', at(-6), DIAL_Y + 154, 12, 12, color=(206, 58, 32, 255), depth=9)


def build():
    L = Look('radio')
    stations(L)
    heading(L)
    scope(L)
    dial(L)
    return L
