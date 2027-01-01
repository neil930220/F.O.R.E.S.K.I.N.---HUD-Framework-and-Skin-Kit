"""O.V.U.M. 0.59 (preview): the two bench windows over GEAR - REPAIR (tile Rpr) and WEAPON MODS (tile Mdf).
gear_A.py calls repair(L) and modding(L) last. Same frame as the INSPECT window (title bar, glyph, X, light rim).

  Rpr  rect   the REPAIR window: traits _on, _now _aft (condition 0..1 now / after), _n rows, _sel (rows picked), _hw _hh
    N text (item name in the title bar), Nm (big name), Pa (path), I image (the item, scripts place it in _ix _iy _iw _ih)
    _cap the most the Repair skill reaches (1 = no limit), Cx text ("MAX 77%"), Cn Ca text (condition now / after), rows K0..K3 (_has _up): Ic image, L V A text (label, now, after)
    Sk text (skill line), Ct text (how many fit), rows R0..R6 (_has _hov _sel _dim, _src = the part's place in *OVUMBf): I image, N S G text
    Us text (what is used up), Go rect (_act _hov): L text; Cls rect (_hov)
  Mdf  rect   the WEAPON MODS window: traits _on, _sel (card picked)
    N Nm Pa text, I image; cards C0..C2 (_has _st 0 empty 1 carried 2 fitted, _hov _sel): I image, N D S text
    stats V0..V5 (_has _up): L N A text; Go rect (_act _hov): L text; Cls rect (_hov)
"""
from looklib import X

HAIR = 2 / 3

OV = 'FORESKIN\\Addons\\OVUM\\'
BK = OV + 'bank\\'
NONE = 'FORESKIN\\Prompt\\none.dds'
PAGE_W, PAGE_H = 1706, 960
PAPER, SILVER, MUTED = (236, 233, 217), (192, 196, 194), (128, 134, 132)
SAGE, AMBER, GOOD = (205, 212, 170), (236, 178, 86), (134, 201, 122)
INK = (23, 25, 26)
BG, TITLE, RULE, EDGE = (3, 4, 5), (25, 27, 27), (38, 41, 42), (75, 79, 82)
ROW, STRIPE = (17, 18, 18), (60, 62, 64)
CLOSE, CLOSE_HOT = (65, 12, 12), (122, 23, 18)
TB = 25.3333                     # title bar


def par(trait, ops=''):
    return X('<copy src="parent()" trait="%s"/>%s' % (trait, ops))


def on():
    return X('<copy src="me()" trait="_on"/>')


def has():
    return X('<copy src="me()" trait="_has"/>')


def mix(trait, off, lit):
    """a colour that goes from off to lit when the parent's trait is 1"""
    out = ''
    for ch, a, b in zip(('red', 'green', 'blue', 'alpha'), tuple(off) + (255,) * (4 - len(off)), tuple(lit) + (255,) * (4 - len(lit))):
        out += '<%s><copy src="parent()" trait="%s"/><mul>%d</mul><add>%d</add></%s>' % (ch, trait, b - a, a, ch)
    return X(out)


def frame(L, key, w, h, glyph, word, **traits):
    f = L.rect(key, (PAGE_W - w) / 2, (PAGE_H - h) / 2 - 10, depth=42, visible=on(), _on=0, _hw=w, _hh=h, **traits)
    f.image('Bg', 0, 0, w, h, color=BG, depth=1)          # 0.59: fully opaque, nothing of the page shows through
    f.image('Tb', 1, 1, w - 2, TB - 1, color=TITLE, depth=1.2)
    f.image('Gl', 7, 6, 14, 14, tex=OV + glyph + '.dds', color=(170, 173, 172), depth=2)
    f.text('Tt', 28, 9.6, word, font='B', zoom=56, color=SILVER, depth=3)
    f.text('N', X('<copy src="sibling(Tt)" trait="width"/><add>38</add>'), 9.6, zoom=56, color=MUTED, depth=3)
    c = f.rect('Cls', w - 24, 3.3333, depth=3, _hov=0, _hw=20, _hh=18.6667)
    c.image('F', 0, 0, 20, 18.6667, color=CLOSE, depth=1)
    c.image('H', 0, 0, 20, 18.6667, color=CLOSE_HOT, depth=1.2, visible='_hov')
    c.text('T', 10, 6, 'X', font='B', zoom=56, justify=2, color=(214, 216, 216), depth=2)
    f.image('E1', 0, 0, w, HAIR, color=EDGE, depth=9)
    f.image('E2', 0, h - HAIR, w, HAIR, color=EDGE, depth=9)
    f.image('E3', 0, 0, HAIR, h, color=EDGE, depth=9)
    f.image('E4', w - HAIR, 0, HAIR, h, color=EDGE, depth=9)
    return f


def stage(f, x, y, w, h):
    f.image('Ps', x, y, w, h, tex=BK + 'istripe.dds', color=STRIPE, depth=1.2)
    f.image('Pr', x, y + h, w, HAIR, color=RULE, depth=1.6)


def button(f, x, y, w, word):
    """the page's paper button; grey and flat while it cannot be used (_act 0)"""
    b = f.rect('Go', x, y, depth=5, _act=0, _hov=0, _hw=w, _hh=42)
    b.image('Off', 0, 0, w, 42, tex=OV + 'index_tab.dds', color=(92, 95, 90, 150), depth=1,
            visible=par('_act', '<eq>0</eq>'))
    b.image('Plate', 0, 0, w, 42, tex=OV + 'index_tab.dds', color=(204, 210, 174), depth=1, visible='_act')
    b.image('Hot', 0, 0, w, 42, tex=OV + 'index_tab.dds', color=(242, 242, 208), depth=2, visible='_hov')
    b.text('L', w / 2, 17, word, font='B', justify=2, color=INK, zoom=75, depth=3)


# ---------------------------------------------------------------- REPAIR
RW, RH = 840, 508
LEFT = 400                       # width of the left half
LIST_Y, LIST_P, LIST_N = 61.3333, 48, 7
BAR_X, BAR_W, BAR_Y = 16, LEFT - 32, 294


def repair(L):
    # _op .. _ok: OVUM.dll's OVUM:Bench (editor/ovum/bench.h) and BnRpr.gek talk through these
    f = frame(L, 'Rpr', RW, RH, 'be_wrench', 'REPAIR', _now=0, _aft=0, _cap=1, _n=0, _top=0, _rows=0, _op=0, _ck=0,
              _ckr=0, _ai=0, _ac=0, _snd=0, _used=0, _ok=0, _hp=0, _mf=0, _worn=0,
              _ix=30, _iy=TB + 14, _iw=LEFT - 60, _ih=150)
    stage(f, 1, TB, LEFT - 1, 178)
    f.image('I', 0, 0, 1, 1, tex=NONE, depth=4)
    f.image('Split', LEFT, TB, HAIR, RH - TB - 60, color=RULE, depth=1.4)
    # 0.59.2: two units higher - a two-line name ended 0.6 into the bar's MAX label (bench_fit.py)
    f.text('Pa', 16, 212, zoom=54, color=MUTED, depth=3)
    f.text('Nm', 16, 230, font='B', zoom=92, color=PAPER, depth=3, wrap=LEFT - 32)
    # the condition bar: what it has now, and on top of it what the picked parts add
    f.text('Kc', BAR_X, BAR_Y - 23, 'CONDITION', font='B', zoom=56, color=SILVER, depth=3)
    f.text('Ca', BAR_X + BAR_W, BAR_Y - 25, font='B', justify=4, zoom=78, color=GOOD, depth=3)
    ar = X('<copy src="sibling(Ca)" trait="x"/><sub><copy src="sibling(Ca)" trait="width"/></sub><sub>19</sub>')
    f.image('Ar', ar, BAR_Y - 26.6667, 12, 12, tex=OV + 'be_to.dds', color=MUTED, depth=3, visible=par('_n'))
    f.text('Cn', X('<copy src="sibling(Ar)" trait="x"/><sub>7</sub>'), BAR_Y - 25, font='B', justify=4, zoom=78,
           color=PAPER, depth=3)
    f.image('Track', BAR_X, BAR_Y, BAR_W, 9.3333, color=(44, 47, 47), depth=2)
    f.image('Gain', BAR_X, BAR_Y, par('_aft', '<mul>%d</mul>' % BAR_W), 9.3333, color=GOOD, depth=3)
    f.image('Now', BAR_X, BAR_Y, par('_now', '<mul>%d</mul>' % BAR_W), 9.3333, color=(214, 211, 192), depth=4)
    # the most his Repair skill reaches (_cap 0..1, 1 = no limit): an amber mark, the rest of the bar goes dark red
    cap = '<copy src="parent()" trait="_cap"/>'
    capped = X(cap + '<lt>0.995</lt>')
    f.image('Cz', X(cap + '<mul>%d</mul><add>%d</add>' % (BAR_W, BAR_X)), BAR_Y,
            X(cap + '<mul>-%d</mul><add>%d</add>' % (BAR_W, BAR_W)), 9.3333, color=(58, 25, 21), depth=4.5, visible=capped)
    f.image('Cm', X(cap + '<mul>%d</mul><add>%g</add>' % (BAR_W, BAR_X - HAIR)), BAR_Y - 3.3333, HAIR * 2, 16, color=AMBER,
            depth=6, visible=capped)
    f.text('Cx', BAR_X + 88, BAR_Y - 23, zoom=56, color=AMBER, depth=3, visible=capped)
    for i in (1, 2, 3):
        f.image('T%d' % i, BAR_X + BAR_W * i / 4 - HAIR, BAR_Y, HAIR * 2, 9.3333, color=BG, depth=5)
    # what changes with it
    k = f.repeat('K', 4, BAR_X, BAR_Y + 23.3333, dy=26, depth=2, visible=has(), _has=0, _up=0)
    k.image('B', 0, 0, BAR_W, 23.3333, color=ROW, depth=1)
    k.image('Ic', 6, 5.3333, 12.6667, 12.6667, tex=BK + 'st_cnd.dds', color=(168, 176, 180), depth=2)
    k.text('L', 28, 8.6, zoom=60, color=SILVER, depth=3)
    k.text('A', BAR_W - 8, 8.6, font='B', justify=4, zoom=62, color=mix('_up', SILVER, GOOD), depth=3)
    k.image('To', X('<copy src="sibling(A)" trait="x"/><sub><copy src="sibling(A)" trait="width"/></sub><sub>17</sub>'),
            6, 10, 10, tex=OV + 'be_to.dds', color=MUTED, depth=3, visible='_up')
    k.text('V', X('<copy src="sibling(To)" trait="x"/><sub>7</sub>'), 8.6, justify=4, zoom=60, color=SILVER, depth=3,
           visible='_up')

    # the right half: what it can be repaired with
    x, w = LEFT + 1, RW - LEFT - 2
    f.image('Lh', x, TB, w, LIST_Y - TB, color=(12, 13, 14), depth=1.2)
    f.image('Lr', x, LIST_Y - HAIR, w, HAIR, color=RULE, depth=1.6)
    f.text('Lt', x + 14, TB + 14.6, 'REPAIR WITH', font='B', zoom=66, color=PAPER, depth=3)
    f.text('Ct', x + w - 14, TB + 14.6, justify=4, zoom=58, color=MUTED, depth=3)
    f.text('Em', x + w / 2, LIST_Y + 150, 'YOU CARRY NOTHING THAT FITS', justify=2, zoom=66, color=MUTED, depth=3,
           visible=par('_n', '<eq>-1</eq>'))
    r = f.repeat('R', LIST_N, x, LIST_Y, dy=LIST_P, depth=3, visible=has(), _has=0, _hov=0, _sel=0, _dim=0, _src=0,
                 _hw=w, _hh=LIST_P, _ix=8, _iy=4, _iw=76, _ih=LIST_P - 9)
    r.image('Hot', 0, 0, w, LIST_P - HAIR, color=(224, 234, 239, 18), depth=1, visible='_hov')
    r.image('Sel', 0, 0, w, LIST_P - HAIR, color=(134, 201, 122, 34), depth=1.2, visible='_sel')
    r.image('Bar', 0, 0, 3.3333, LIST_P - HAIR, color=GOOD, depth=1.4, visible='_sel')
    r.image('Rule', 0, LIST_P - HAIR, w, HAIR, color=(27, 29, 30), depth=1.6)
    r.image('I', 0, 0, 1, 1, tex=NONE, depth=2)
    # 0.59: a part that adds nothing now is dim and cannot be picked (_dim)
    r.text('N', 96, 12, font='B', zoom=66, color=mix('_dim', PAPER, (110, 114, 112)), depth=3)
    r.text('S', 96, 29.3333, zoom=54, color=MUTED, depth=3)
    r.text('G', w - 48, 19, font='B', justify=4, zoom=74, color=mix('_dim', GOOD, (92, 96, 94)), depth=3)
    r.image('Bx', w - 33.3333, 15.3333, 16.6667, 16.6667, tex=OV + 'be_box.dds', color=(150, 156, 154), depth=2)
    r.image('Ck', w - 33.3333, 15.3333, 16.6667, 16.6667, tex=OV + 'be_check.dds', color=GOOD, depth=3, visible='_sel')
    foot(f, RW, RH, 212)


def foot(f, w, h, bw):
    y = h - 60
    f.image('Fb', 1, y, w - 2, 59, color=(12, 13, 14), depth=1.2)
    f.image('Fr', 1, y, w - 2, HAIR, color=RULE, depth=1.6)
    f.text('Sk', 16, y + 18.6, zoom=60, color=SILVER, depth=3)
    f.text('Us', 16, y + 37.3, zoom=56, color=AMBER, depth=3)
    button(f, w - bw - 12, y + 9.3333, bw, ' ')


# ---------------------------------------------------------------- WEAPON MODS
MW, MH = 940, 584
STAGE_H = 236
CARD_X, CARD_W, CARD_H, CARD_G = 13, 296, 142, 13
CARD_Y = TB + STAGE_H + 18
STAT_Y = CARD_Y + CARD_H + 13


def modding(L):
    f = frame(L, 'Mdf', MW, MH, 'be_mod', 'WEAPON MODS', _sel=0, _op=0, _ck=0, _ckr=0, _snd=0, _worn=0, _hp=0, _mf=0, _ok=0, _ix=250, _iy=TB + 12, _iw=440, _ih=STAGE_H - 34)
    stage(f, 1, TB, MW - 2, STAGE_H)
    f.text('Pa', 16, TB + 17, zoom=54, color=MUTED, depth=3)
    f.text('Nm', 16, TB + 36, font='B', zoom=92, color=PAPER, depth=3, wrap=230)
    f.image('I', 0, 0, 1, 1, tex=NONE, depth=4)
    c = f.repeat('C', 3, CARD_X, CARD_Y, dx=CARD_W + CARD_G, depth=3, visible=has(), _has=0, _st=0, _hov=0, _sel=0, _k=0,
                 _hw=CARD_W, _hh=CARD_H, _ix=10, _iy=34, _iw=78, _ih=66, _nl=1)
    st = lambda n: par('_st', '<eq>%d</eq>' % n)
    # a lead from the card up to the gun
    c.image('La', CARD_W / 2, -38, HAIR, 38, color=(120, 126, 126), depth=5)
    c.image('Lb', CARD_W / 2 - 3, -44, 6.6667, 6.6667, color=(214, 211, 192), depth=5)
    c.image('B', 0, 0, CARD_W, CARD_H, color=(14, 15, 16), depth=1)
    c.image('Hd', 0, 0, CARD_W, 24, color=(27, 29, 30), depth=1.2)
    c.image('Hot', 0, 0, CARD_W, CARD_H, color=(224, 234, 239, 14), depth=1.4, visible='_hov')
    c.text('Sl', 10, 8.6, font='B', zoom=54, color=MUTED, depth=3)
    c.text('S0', CARD_W - 10, 8.6, 'NOT CARRIED', justify=4, zoom=54, color=MUTED, depth=3, visible=st(0))
    c.text('S1', CARD_W - 10, 8.6, 'YOU HAVE ONE', font='B', justify=4, zoom=54, color=AMBER, depth=3, visible=st(1))
    c.text('S2', CARD_W - 10, 8.6, 'FITTED', font='B', justify=4, zoom=54, color=GOOD, depth=3, visible=st(2))
    c.image('Cell', 8, 32, 82, 70, color=(21, 23, 24), depth=1.2)
    c.image('I', 0, 0, 1, 1, tex=NONE, depth=2)
    c.text('N', 100, 40, font='B', zoom=68, color=PAPER, depth=3, wrap=CARD_W - 108)
    # 0.59.2: the words start under the name - _nl its lines (1 or 2, OVUM.dll); 18 units a name line
    c.text('D', 100, X('<copy src="parent()" trait="_nl"/><mul>18</mul><add>40</add>'), zoom=58, color=SILVER, depth=3,
           wrap=CARD_W - 108)
    c.image('Er', 8, 109.3333, CARD_W - 16, HAIR, color=RULE, depth=1.6)
    c.text('G', 10, 120.6667, font='B', zoom=64, color=GOOD, depth=3)
    for k, x, y, w, h in (('Ft', 0, 0, CARD_W, 2), ('Fb', 0, CARD_H - 2, CARD_W, 2),
                          ('Fl', 0, 0, 2, CARD_H), ('Fr', CARD_W - 2, 0, 2, CARD_H)):
        c.image(k, x, y, w, h, color=(228, 171, 74), depth=4, visible='_sel')
    f.text('No', MW / 2, CARD_Y + 62, 'NO MODS ARE MADE FOR THIS WEAPON', justify=2, zoom=70, color=MUTED, depth=3,
           visible=X('<copy src="sibling(C0)" trait="_has"/><eq>0</eq>'))   # 0.59.2: no card at all (not _sel -1)
    # the numbers, now and with the picked mod
    sw = (MW - 2 * CARD_X) / 6
    f.image('Vb', CARD_X, STAT_Y, MW - 2 * CARD_X, 62, color=(14, 15, 16), depth=1.2)
    v = f.repeat('V', 6, CARD_X, STAT_Y, dx=sw, depth=3, visible=has(), _has=0, _up=0)
    v.image('Dv', 0, 10, HAIR, 42, color=RULE, depth=1)
    v.text('L', 14, 15, zoom=54, color=MUTED, depth=3)
    v.text('N', 14, 40, font='B', zoom=80, color=mix('_up', SILVER, MUTED), depth=3)
    v.image('To', X('<copy src="sibling(N)" trait="width"/><add>21</add>'), 36.6667, 11.3333, 11.3333, tex=OV + 'be_to.dds',
            color=MUTED, depth=3, visible='_up')
    v.text('A', X('<copy src="sibling(To)" trait="x"/><add>18</add>'), 40, font='B', zoom=80, color=GOOD, depth=3,
           visible='_up')
    foot(f, MW, MH, 176)


# ---------------------------------------------------------------- the two keys on the SELECTED card
def keys(c, w, h):
    """REPAIR and MODS beside the big button of the SELECTED card (weapons and armour; _has 0 = not for this item)"""
    x0, gap = 200, 6.6667
    bw = (w - 12 - x0 - gap) / 2
    for i, (key, word) in enumerate((('Kr', 'REPAIR'), ('Km', 'MODS'))):
        b = c.rect(key, x0 + i * (bw + gap), h - 54, depth=8, visible=has(), _has=0, _en=1, _hov=0, _hw=bw, _hh=42)
        b.image('B', 0, 0, bw, 42, color=(30, 33, 34, 214), depth=1)
        b.image('H', 0, 0, bw, 42, color=(224, 234, 239, 26), depth=2, visible='_hov')
        b.image('U', 0, 42 - 2, bw, 2, color=SAGE, depth=3, visible='_hov')
        b.image('Ic', 11.3333, 14, 14, 14, tex=OV + ('be_wrench', 'be_mod')[i] + '.dds', color=mix('_en', (90, 94, 92), SAGE),
                depth=3)
        b.text('L', 32, 17, word, font='B', zoom=62, color=mix('_en', (104, 108, 106), PAPER), depth=3)


# ---------------------------------------------------------------- 0.59: DROP... - the amount window (B.A.N.K.'s Amt)
# B.A.N.K.'s amount picker (tools/bank/gen_frame.py AMT_*, BANK\Ctx.gek), the same places and sizes, as O.V.U.M.'s tile
# Qty over GEAR: a title bar (the name in caps, a square X), a slider (dark track, tan fill up to a metal knob), - / the
# amount / + / "/ most", the weight line (B.A.N.K.'s price line), a footer with HALF / ALL left and a light OK right.
# BnAmt.gek hit-tests the same numbers (AMT_BTN).
AMT_W, AMT_H, AMT_TH, AMT_FY = 300, 124, 24, 90
AMT_SX, AMT_SY, AMT_SW, AMT_SH, AMT_KW, AMT_KH = 12, 47, 168, 7, 7, 15
AMT_BTN = (('HALF', 12, 101, 44, 16), ('ALL', 60, 101, 44, 16), ('OK', 216, 100, 72, 18),
           ('-', 192, 42, 17, 17), ('+', 248, 42, 17, 17), ('X', 281, 5, 14, 14))
A = lambda h: ((h >> 16) & 255, (h >> 8) & 255, h & 255)


def amount(L):
    f = L.rect('Qty', (PAGE_W - AMT_W) / 2, (PAGE_H - AMT_H) / 2, depth=44, visible=on(), _on=0, _hw=AMT_W, _hh=AMT_H,
               _max=1, _am=1, _new=1, _drg=0, _wt=0, _wn=0, _op=0, _dn=0, _dd=0)
    aw = AMT_W - 2
    f.image('Ed', 0, 0, AMT_W, AMT_H, color=A(0x383C40), depth=1)
    f.image('TB', 1, 1, aw, AMT_TH - 1, color=A(0x2B2F33), depth=1.2)
    f.image('TR', 1, AMT_TH, aw, 1, color=A(0x0B0A0D), depth=1.2)
    # O.V.U.M.'s text rule: a line's middle sits at y + 0.05 x zoom (B.A.N.K.'s places are for its own font)
    mid = lambda c, z: c - 0.05 * z
    f.text('N', 10, mid(AMT_TH / 2, 58), ' ', zoom=58, color=A(0xE2E4E4), depth=3)
    f.image('BD', 1, AMT_TH + 1, aw, AMT_FY - AMT_TH - 2, color=A(0x151718), depth=1.2)
    f.image('FR', 1, AMT_FY - 1, aw, 1, color=A(0x2C2F31), depth=1.2)
    f.image('FT', 1, AMT_FY, aw, AMT_H - AMT_FY - 1, color=A(0x1C1F22), depth=1.2)
    f.image('SE', AMT_SX - 1, AMT_SY - 1, AMT_SW + 2, AMT_SH + 2, color=A(0x2A2D30), depth=1.4)
    f.image('ST', AMT_SX, AMT_SY, AMT_SW, AMT_SH, color=A(0x0C0E0F), depth=1.6)
    f.image('Fl', AMT_SX, AMT_SY, 1, AMT_SH, color=A(0xBBA069), depth=1.8)
    b3, b4 = AMT_BTN[3], AMT_BTN[4]
    nx = b3[1] + b3[3] + 3
    nw = b4[1] - 3 - nx
    f.image('QE', nx, b3[2], nw, b3[4], color=A(0x24272A), depth=1.4)
    f.image('QB', nx + 1, b3[2] + 1, nw - 2, b3[4] - 2, color=A(0x090B0D), depth=1.6)
    f.text('Q', nx + nw / 2, mid(b3[2] + b3[4] / 2, 56), ' ', font='B', justify=2, zoom=56, color=A(0xE2E4E4), depth=3)
    f.text('M', b4[1] + b4[3] + 4, mid(b3[2] + b3[4] / 2, 54), ' ', zoom=54, color=A(0x8C9093), depth=3)
    # the weight now and after (B.A.N.K.'s price line): BnAmt.gek hides it for things that weigh nothing
    f.image('Cu', AMT_SX, AMT_SY + 17, 10, 10, tex=BK + 'st_wg.dds', color=A(0x8C8478), depth=3, visible=par('_wn'))
    f.text('P', AMT_SX + 14, mid(AMT_SY + 22, 52), ' ', zoom=52, color=A(0x8C9093), depth=3, visible=par('_wn'))
    k = f.rect('Kn', AMT_SX, AMT_SY + AMT_SH / 2 - AMT_KH / 2, depth=2)
    k.image('R', 0, 0, AMT_KW, AMT_KH, color=A(0xB4B8BC), depth=1)
    k.image('F', 1, 1, AMT_KW - 2, AMT_KH - 2, color=A(0x60666C), depth=1.2)
    k.image('G', 1, 1, AMT_KW - 2, (AMT_KH - 2) / 2, color=A(0xA3A7AC), depth=1.4)
    for i, (lab, x, y, w, h) in enumerate(AMT_BTN):
        ok, sym = lab == 'OK', lab in ('-', '+')
        face, edge, hot = (0x8E949A, 0xC2C6C9, 0xB4BABF) if ok else (0x23272A, 0x3A3E42, 0x353B40)
        if lab == 'X':
            face, edge, hot = (0x410C0C, 0x410C0C, 0x7A1712)
        b = f.rect('B%d' % i, x, y, depth=2, _hov=0, _hw=w, _hh=h)
        b.image('E', 0, 0, w, h, color=A(edge), depth=1)
        b.image('F', 1, 1, w - 2, h - 2, color=A(face), depth=1.2)
        b.image('H', 1, 1, w - 2, h - 2, color=A(hot), depth=1.6, visible='_hov')
        if ok:
            b.image('G', 1, 1, w - 2, (h - 2) * 3 / 4, color=A(0xD6DADC) + (90,), depth=1.4)
        if sym:
            b.image('S1', w / 2 - 4, h / 2 - 1, 8, 2, color=A(0xE2E4E4), depth=2)
            if lab == '+':
                b.image('S2', w / 2 - 1, h / 2 - 4, 2, 8, color=A(0xE2E4E4), depth=2)
        else:
            # 0.59: OK says what it does
            b.text('T', w / 2, mid(h / 2, 52), 'DROP' if ok else lab, font='B' if ok else 'F', justify=2, zoom=52,
                   color=A(0x26282B) if ok else A(0xE2E4E4), depth=3)
