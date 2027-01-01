"""O.V.U.M. DATA / NOTES - look A.  THIS IS A LOOK FILE (layout, colours, fonts, pictures).

0.57: the stock Pip-Boy's notes: the list left, the picked note as a sheet of paper right; a holotape gets a tape deck with
PLAY / STOP in the heading and its words on the sheet. Tiles under P/D/Nt (0, 0 = the panel's top left).
Run `python3 make.py`, `python3 check.py`, `python3 preview.py --page notes`. API: looklib.py's top.

CONTRACT (check.py enforces it) - the game's scripts / OVUM.dll write into these tiles:
  Nf0..Nf3 rect  filters ALL / QUEST / NEW / TAPES: traits _act _hov, _hw _hh = click area
  R0..R16  rect  note rows: traits _has (used - keep visible=USED), _hov _sel, _nw (not read yet), _qs (belongs to the
                 tracked quest), _hw _hh. Children N (name) text, Ic image (the kind's picture: dt_note / dt_tape / dt_pic).
                 _tw here and in Hd = the room for the name: a longer one is cut to fit, with "..."
                 One column, the same distance apart (L.repeat).
  Pb0 Pb1  rect  PREV / NEXT: _hov _hw _hh.   Pg text "1 / 3".
  Hd       rect  the picked note's heading: traits _kd (0 note, 1 holotape, 2 picture), _has, _qs (it belongs to a quest).
                 Children Kd (kind) Nm (name) Qs (the quest's name) text
  Bp       rect  PLAY / STOP: traits _on (shown for a tape the stock Pip-Boy plays: a sound note with its sound, a voice
                 note with topic + speaker), _hov, _ply (playing), _rz (the reels' turn, radians, + =
                 counter-clockwise; OVUM.dll turns them while it plays), _hw _hh. Child L text.
  Bw       window  the sheet's text: trait _sy (scrolled down by), _h (its height). Children Tx Ty Tz text (the note's words;
                 a long note goes on in the next one: the engine draws at most ~15000 letters of one text), one below
                 the other. The words' whole height = Tz's y + height + _sy.
  Im       image the picture of a picture note: page traits _iw _ih = its size (the script fits it into Ib's box
                 _bw x _bh), shown when _iw > 0.    Ib rect  that box
  Sb       rect  scroll bar of the text: _on _hov _ty _th, _hw _hh. Child Th image = the thumb.
"""
import os
from looklib import Look, X

OV = 'FORESKIN\\Addons\\OVUM\\'
PAPER = (232, 232, 219)
STEEL = (204, 214, 218)
MUTED = (150, 161, 163)
INK = (25, 28, 24)
SAGE = (203, 211, 168)
AMBER = (255, 196, 92)
RULE = (197, 208, 211, 43)
DARK = (4, 7, 9, 142)
HAIR = 2 / 3
TOP, END, LEFT, EDGE = 106, 888, 24, 1682
LIST_W, DETAIL = 600, 638
WIDTH = EDGE - DETAIL                       # 1044
FILTER_H, ROWS, ROW_H = 40, 17, 40
PAGES_Y = TOP + FILTER_H + ROWS * ROW_H     # 826
HEAD_H = 92
SHEET_Y = TOP + HEAD_H + 6                  # 204
USED = X('<copy src="me()" trait="_has"/>')
SHOWN = X('<copy src="me()" trait="_on"/>')


def art(name):
    return OV + name + '.dds'


def flag(trait, off, on):
    return X(''.join('<%s><copy src="parent()" trait="%s"/><mul>%d</mul><add>%d</add></%s>' % (ch, trait, b - a, a, ch)
                     for ch, a, b in zip(('red', 'green', 'blue'), off, on)) + '<alpha>255</alpha>')


def name_ink():
    """read = MUTED, not read yet = PAPER, picked = INK (a picked note counts as read: _nw 0)"""
    return X(''.join('<%s><copy src="parent()" trait="_nw"/><mul>%d</mul><add><copy src="parent()" trait="_sel"/>'
                     '<mul>%d</mul></add><add>%d</add></%s>' % (ch, p - m, i - m, m, ch)
                     for ch, m, p, i in zip(('red', 'green', 'blue'), MUTED, PAPER, INK)) + '<alpha>255</alpha>')


def chips(L, prefix, labels, x, y, w, h, gap=4):
    """filter buttons: a plain block with a line under it (like CLOSE's hover, 0.57)"""
    for i, label in enumerate(labels):
        c = L.rect('%s%d' % (prefix, i), x + i * (w + gap), y, depth=6, _act=int(i == 0), _hov=0, _hw=w, _hh=h)
        c.image('Hot', 0, 0, w, h, color=(192, 206, 214, 30), visible='_hov')
        c.image('On', 0, 0, w, h, color=(203, 211, 168, 40), depth=2, visible='_act')
        c.image('OnL', 0, h - 1.4, w, 1.4, color=(214, 220, 190, 220), depth=3, visible='_act')
        c.text('L', w / 2, h / 2 - 3.3, label, font='B', zoom=62, justify=2, color=flag('_act', STEEL, PAPER))


def pager(L, x, y, w, h):
    L.image('Pages', x, y, w, h, color=(4, 6, 9, 152), depth=2)
    L.image('PageLine', x, y, w, HAIR, color=RULE, depth=3)
    bw = 136
    for i, label in enumerate(('PREV', 'NEXT')):
        b = L.rect('Pb%d' % i, x + 10 + i * (w - 20 - bw), y + (h - 42) / 2, depth=6, _hov=0, _hw=bw, _hh=42)
        b.image('Focus', 0, 5, bw, 32, tex=art('index_tab'), color=SAGE, visible='_hov')
        ink = flag('_hov', STEEL, INK)
        b.image('Chevron', 18 + (bw - 54) * i, 12, 18, 18, tex=art('tk_' + label.lower()), color=ink, depth=2)
        b.text('L', bw / 2 + 11 - 22 * i, 17.5, label, font='B', justify=2, color=ink, zoom=66)
    L.text('Pg', x + w / 2, y + h / 2 - 3.4, color=STEEL, justify=2, zoom=68)


def journal(L):
    L.image('Journal', LEFT, TOP, LIST_W, END - TOP, color=DARK)
    L.image('FilterBand', LEFT, TOP, LIST_W, FILTER_H, color=(5, 7, 9, 139), depth=2)
    L.image('FilterLine', LEFT, TOP + FILTER_H - HAIR, LIST_W, HAIR, color=RULE, depth=3)
    chips(L, 'Nf', ('ALL', 'QUEST', 'NEW', 'TAPES'), LEFT, TOP, (LIST_W - 12) / 4, FILTER_H)
    r = L.repeat('R', ROWS, LEFT, TOP + FILTER_H, dy=ROW_H, depth=6, visible=USED,
                 _has=0, _hov=0, _sel=0, _nw=0, _qs=0, _tw=LIST_W - 49 - 68, _hw=LIST_W, _hh=ROW_H)
    r.image('Base', 0, 0, LIST_W, ROW_H, color=(25, 27, 28, 115))
    r.image('Hot', 0, 0, LIST_W, ROW_H, color=(190, 202, 201, 44), visible='_hov', depth=2)
    r.image('Selected', 0, 0, LIST_W, ROW_H, tex=art('tk_strip'), visible='_sel', depth=3)
    r.image('Line', 0, ROW_H - HAIR, LIST_W, HAIR, color=RULE, depth=4)
    r.image('Ic', 14, 9, 22, 22, tex=art('dt_note'), color=name_ink(), depth=5)
    r.text('N', 49, 16.5, color=name_ink(), zoom=68)
    r.image('Flag', LIST_W - 60, 11, 18, 18, tex=art('tk_flag'), color=flag('_sel', SAGE, INK), depth=5, visible='_qs')
    r.image('Dot', LIST_W - 27, 15.5, 9, 9, tex=art('dt_dot'), color=AMBER, depth=5, visible='_nw')
    pager(L, LEFT, PAGES_Y, LIST_W, END - PAGES_Y)


def heading(L):
    L.image('Band', DETAIL, TOP, WIDTH, HEAD_H, color=(4, 6, 9, 184), depth=2)
    L.image('BandLine', DETAIL, TOP + HEAD_H - HAIR, WIDTH, HAIR, color=RULE, depth=3)
    h = L.rect('Hd', DETAIL, TOP, depth=6, visible=USED, _has=0, _kd=0, _qs=0,
               _tw=X('<copy src="me()" trait="_kd"/><eq>1</eq><mul>-326</mul><add>%d</add>' % (WIDTH - 94 - 22)))
    kind = lambda n: X('<copy src="parent()" trait="_kd"/><eq>%d</eq>' % n)
    for n, icon in enumerate(('dt_note', 'dt_tape', 'dt_pic')):
        h.image('K%d' % n, 24, 22, 48, 48, tex=art(icon), color=SAGE, depth=2, visible=kind(n))
    h.text('Kd', 94, 25, font='B', zoom=62, color=SAGE)
    h.text('Nm', 94, 55, font='B', zoom=112, color=(243, 241, 227))
    after = lambda d: X('<copy src="sibling(Kd)" trait="width"/><add>%d</add>' % (94 + d))
    h.image('Qf', after(16), 19, 13, 13, tex=art('tk_flag'), color=STEEL, depth=2, visible='_qs')
    h.text('Qs', after(36), 25, font='B', zoom=62, color=STEEL, visible='_qs')
    # the tape deck (holotapes): the cassette with its two reels and PLAY / STOP
    b = L.rect('Bp', EDGE - 22 - 176, TOP + 23, depth=6, _on=0, _hov=0, _ply=0, _rz=0, _hw=176, _hh=46, visible=SHOWN)
    b.image('Plate', 0, 0, 176, 46, tex=art('index_tab'), color=flag('_ply', SAGE, AMBER))
    b.image('Hot', 0, 0, 176, 46, tex=art('index_tab'), color=(245, 244, 222), depth=2, visible='_hov')
    b.image('Go', 24, 13, 20, 20, tex=art('dt_play'), color=INK, depth=3, visible=X('<copy src="parent()" trait="_ply"/><eq>0</eq>'))
    b.image('Halt', 24, 13, 20, 20, tex=art('dt_stop'), color=INK, depth=3, visible='_ply')
    b.text('L', 101, 19.4, font='B', justify=2, zoom=70, color=INK)
    turn = X('<copy src="parent()" trait="_rz"/>')
    c = b.rect('Tape', -148, -14, depth=2, _rz=turn)
    c.image('Shell', 0, 0, 122, 74, tex=art('dt_shell'), depth=1)
    for i, name in enumerate(('Ra', 'Rb')):
        c.image(name, 27 + 40 * i, 20, 28, 28, tex=art('dt_reel'), color=(214, 214, 200), depth=2,
                rotateangle=turn, rotateaxisx=14, rotateaxisy=14)


def _font_line():
    """the line height of FORESKIN_Bender.fnt (font 27, the text font F): the float at the start of the engine's .fnt"""
    import struct
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, '..', '..', '..', 'eft', 'textures', 'fonts', 'FORESKIN_Bender.fnt'),):
        try:
            with open(p, 'rb') as fh:
                return struct.unpack('<f', fh.read(4))[0]
        except OSError:
            pass
    return 23.0


FONT_LINE = _font_line()


def sheet(L):
    h = END - SHEET_Y                       # 684
    L.image('Back', DETAIL, SHEET_Y, WIDTH, h, color=DARK)
    L.image('Sheet', DETAIL + 14, SHEET_Y + 10, WIDTH - 28, h - 20, tex=art('nt_paper'), color=(214, 211, 192), depth=2,
            visible=X('<copy src="sibling(Hd)" trait="_has"/>'))
    # 0.57: the window is a whole number of text lines (N x the font's line height at zoom 78, from the .fnt), and the
    # script scrolls by whole lines (_ln), so the window's top and bottom edges always fall in the gap between two lines.
    # The ink of a Bender line spans y - 3.3 .. y + 14 units (measured on the renderer, line pitch 17.94), so the gap is
    # only ~0.6 units: LEAD puts the window edge in its middle. The window sits 2.4 lower, so the first line is where a
    # 6-unit lead-in put it. LEAD is the one number to change if the in-game shot shows a sliver of a line.
    line = FONT_LINE * 78 / 100.0
    lead = 3.6
    n = int((h - 92 - 8) // line)
    wx, wy, ww, wh = DETAIL + 96, SHEET_Y + 46 + (6 - lead), WIDTH - 196, round(n * line, 2)   # 848 x 574.08 (32 lines)
    w = L.window('Bw', wx, wy, ww, wh, depth=5, visible=X('<copy src="sibling(Hd)" trait="_has"/>'), _sy=0, _h=wh,
                 _ln=round(line, 4))
    y = X('<copy src="parent()" trait="_sy"/><mul>-1</mul><add>%g</add>' % lead)
    for name in ('Tx', 'Ty', 'Tz'):
        w.text(name, 0, y, zoom=78, wrap=ww - 6, color=(34, 33, 28))
        y = X('<copy src="sibling(%s)" trait="y"/><add><copy src="sibling(%s)" trait="height"/></add>' % (name, name))
    L.rect('Ib', DETAIL + WIDTH / 2, SHEET_Y + h / 2, _bw=WIDTH - 110, _bh=h - 72)
    L.image('Im', X('<copy src="parent()" trait="_iw"/><mul>-0.5</mul><add>%g</add>' % (DETAIL + WIDTH / 2)),
            X('<copy src="parent()" trait="_ih"/><mul>-0.5</mul><add>%g</add>' % (SHEET_Y + h / 2)),
            X('<copy src="parent()" trait="_iw"/>'), X('<copy src="parent()" trait="_ih"/>'), depth=6,
            visible=X('<copy src="parent()" trait="_iw"/><gt>0</gt>'))
    s = L.rect('Sb', EDGE - 14 - 40, wy, depth=6, visible=SHOWN, _on=0, _hov=0, _ty=0, _th=wh, _hw=18, _hh=wh)
    s.image('Track', 8, 0, 2, wh, color=(60, 58, 48, 90))
    s.image('Th', 6, X('<copy src="parent()" trait="_ty"/>'), 6, X('<copy src="parent()" trait="_th"/>'),
            color=(52, 50, 42, 220), depth=2)
    s.image('ThH', 5, X('<copy src="parent()" trait="_ty"/>'), 8, X('<copy src="parent()" trait="_th"/>'),
            color=(24, 23, 19), depth=3, visible='_hov')


def build():
    L = Look('notes')
    journal(L)
    heading(L)
    sheet(L)
    return L
