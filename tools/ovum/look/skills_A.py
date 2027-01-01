"""O.V.U.M. SKILLS page - look A.  THIS IS THE LOOK FILE: ChatGPT owns it (layout, colours, fonts, pictures).

Run `python3 make.py` after editing (then `python3 check.py` and `python3 preview.py --page skills`). API: see
looklib.py's top. 0.47 (full-screen frame, coordinator STEP 4): the panel P is the whole screen at 0, 0, 1706 x 960
HUD units (960 = screen height); its tiles sit at 0, 0 in it (top-level x / y = screen units). The navbar is y 0..40,
the page area x 24..1682, y 52..888, the footer line y 900 (the panel look draws them; the key hint is the panel's).
This page: level row y 52..122, sub-tabs y 128..168, the three views y 172..888.

CONTRACT (check.py enforces it) - the game's scripts write into these tiles, so keep their NAMES, KINDS and the listed
children / traits; position, size, colour, font, zoom, depth, pictures and anything else are yours.
  XL XN XC XR text  level "LEVEL 12", next level "13", current XP "1,250 XP", XP to go "750 TO NEXT"
  XB      rect  the XP bar: trait _fr (0..1, the scripts set it)
  Ks0..Ks2 rect sub-tabs SKILLS / PERKS / S.P.E.C.I.A.L.: traits _act (shown tab), _hov, _hw _hh = click area from x / y
  Kn      text  the right side of the sub-tab row (unspent points / tagged count)
  Kv Pv Sv rect the three views, shown one at a time: keep visible=X('<copy src="me()" trait="_on"/>') and _on=0.
                Keep them at x 0, y 0 (the click areas of their rows are taken in page units).
  Kv/K0..K13 rect the skill cards: traits _fr (0..1), _tg (tagged), _mx (maxed), 0.45 _col _row (the card's place
                in the grid, the game sets them: Pip-Boy order, K1..K12 move one slot on while Big Guns shows).
                Children Ab (letter in the icon box) N (name) Tg (TAG mark) Gv (governing S.P.E.C.I.A.L.) V (value)
                text. 0.46: traits _base _gear _chem _other _pen _total (the value by source, 0..100 scale; base + gear +
                chem + other - pen = total) and texts Src/Sb Sg Sc So Sp (the source line, the game writes them).
                0.46b: working traits _ok _shw _pk _ea _ein _ep _enp _rm (OVUM.dll / SkFill.gek write them).
                K13 = Big Guns: trait _on, keep visible=X('<copy src="me()" trait="_on"/>') (shown only while
                the game has the skill - JIP LN bEnableBigGunsSkill). Kv traits _bg _bgv (the game writes them).
  Pv      rect  0.47: trait _rows = how many perk rows the look has (P0..P<_rows - 1>; the scripts read it, no trait = 13).
  Pv/P0..P18 rect the perk rows (0.47: 19, were 13): traits _has (row used - keep visible=X('<copy src="me()" trait="_has"/>')), _hov,
                _sel, _hw _hh = click area. Keep them in one column, the same distance apart (made with L.repeat).
                Children N (perk name), Kd (rank / kind) text. Hit codes 210 + row (SkHit.gek), at most 20 rows.
  Pv/Ps   rect  the perk list's scroll bar (0.33): traits _on (shown - keep visible=X('<copy src="me()" trait="_on"/>')),
                _hov, _ty _th (thumb top / height, the game sets them), _hw _hh = click area (not over a row's).
                Child Th image = the thumb.
  Pv/Pd   rect  perk detail: trait _has. Children Nm Kd Ds text (name, kind, description), Im image (the perk's
                Pip-Boy picture, the game sets its file).
  Sv/Q0..Q6 rect the S.P.E.C.I.A.L. rows: legacy trait _fr. Children N (name) V (value) Nt (note) text.
              0.38: numbers _base _gear _chem _other _pen (penalties, positive) _total; base + gear + chem + other - pen
              = total. Sv _scale: the shared full length (>= 10, a multiple of 5, no cap).
              0.38b: _base = what perk requirements count (points + traits / implants); _perk (optional) = the
              exact perk-requirement value (_base minus permanent penalties).
Names OVUM.dll looks up (Map OVUM OVPV HSF_Root P O Mw Pc Hr Gl Pv) are not allowed for any tile.
"""
from looklib import Look, X

OV = 'FORESKIN\\Addons\\OVUM\\'
NONE = 'FORESKIN\\Prompt\\none.dds'
PAPER = (230, 231, 218)
STEEL = (201, 210, 215)
MUTED = (173, 186, 192)
INK = (23, 27, 25)
SAGE = (196, 208, 156)
GOLD = (247, 201, 106)
RULE = (195, 207, 208, 45)
DARK = (4, 7, 9, 140)
SHOWN = X('<copy src="me()" trait="_on"/>')
# 0.47: the full-screen frame (1706 x 960, page area x 24..1682, y 52..888) - this page's three bands
LEFT, RIGHT = 24, 1682
TOP, END = 172, 888
HAIR = 2 / 3


def tex(key):
    return OV + key + '.dds'


def fraction(size, offset=0):
    return X('<copy src="parent()" trait="_fr"/><max>0</max><min>1</min>'
             '<mul>%g</mul><add>%g</add>' % (size, offset))


def switch(flag, off, on):
    return X(''.join('<%s><copy src="parent()" trait="%s"/><mul>%d</mul><add>%d</add></%s>'
                     % (ch, flag, b - a, a, ch)
                     for ch, a, b in zip(('red', 'green', 'blue'), off, on)) + '<alpha>255</alpha>')


XB_X, XB_W = 209, 1288     # 0.47: the XP bar from 209 to 1497 (was 1142 wide), XN's badge at RIGHT - 172


def level(L):
    # The marker travels with the fill, including at the two ends. 0.47: the level row is y 52..122.
    # 0.56: XLBadge / XNBadge = level\\<level>.dds, set by the game (make_badge.py: 50 pictures, above 50 the last)
    for key, x, lv in (('XL', 58, 11), ('XN', RIGHT - 172, 12)):
        L.image(key + 'Badge', x, 58, 57, 57, tex=OV + 'level\\%d.dds' % lv, depth=3)
        L.text(key, x + 92, 78, font='F', justify=2, color=PAPER, zoom=181)
    xb = L.rect('XB', XB_X, 79, depth=6, _fr=0)
    xb.image('Well', 0, 0, XB_W, 17, tex=tex('sk_track'), depth=1)
    xb.image('Fill', 2, 2, fraction(XB_W - 4), 13, tex=tex('sk_metal'), color=(222, 224, 210), depth=2)
    xb.image('Badge', fraction(XB_W - 4, -16), -27, 36, 16, tex=tex('exp_label'), color=PAPER, depth=3)
    xb.text('Mark', fraction(XB_W - 4, 2), -21, 'EXP', font='B', justify=2, color=INK, zoom=46)
    xb.image('Tip', fraction(XB_W - 4, -5), -11, 14, 10, tex=tex('sk_marker'), color=PAPER, depth=4)
    L.text('XC', XB_X, 103, zoom=60, color=STEEL)
    L.text('XR', XB_X + XB_W, 103, zoom=60, color=STEEL, justify=4)


def tabs(L):
    for i, (label, icon, ix) in enumerate((('SKILLS', 'nav_skills', 42),
                                           ('PERKS', 'stat_medal', 42),
                                           ('S.P.E.C.I.A.L.', 'sec_cards', 21))):
        # 0.47: y 128..168 (the click area), 224 wide, 236 apart
        t = L.rect('Ks%d' % i, 36 + i * 236, 128, depth=8,
                   _act=0, _hov=0, _hw=224, _hh=40)
        t.image('Hot', 1, 5, 222, 30, tex=tex('index_tab'), depth=1,
                color=(116, 125, 105, 154), visible='_hov')
        t.image('Active', 1, 5, 222, 30, tex=tex('index_tab'), depth=2,
                color=(215, 218, 191), visible='_act')
        ink = switch('_act', STEEL, INK)
        t.image('Symbol', ix + 14, 9, 22, 22, tex=tex(icon), color=ink, depth=3)
        t.text('L', 128, 15, label, font='B', justify=2, zoom=70, color=ink)
    L.text('Kn', RIGHT - 18, 143, justify=4, color=STEEL, zoom=60,
           visible=X('<copy src="sibling(Ks0)" trait="_act"/>'))
    L.image('Horizon', LEFT, TOP - HAIR, RIGHT - LEFT, HAIR, color=RULE, depth=3)


def miniature(row, index):
    # Our 4 x 5 atlas is in SkFill order, then SPECIAL order. Crop offsets
    # use scaled HUD units. Inset one unit to isolate adjacent cells.
    row.raw('<image name="Art"><filename>%s</filename><systemcolor>0</systemcolor>'
            '<x>0</x><y>0</y><width>62</width><height>62</height>'
            '<zoom>25</zoom><cropx>%d</cropx><cropy>%d</cropy>'
            '<red>244</red><green>244</green><blue>244</blue><alpha>255</alpha>'
            '<depth>2</depth></image>' % (tex('sk_atlas'), index % 4 * 64 + 1, index // 4 * 64 + 1))
    row.image('Edge', 0, 0, 62, 62, tex=tex('sk_frame'), depth=3)
    row.image('Key', 2, 44, 25, 16, tex=tex('sk_key'), depth=4)


PIC = 84            # 0.47: portrait size on the cards and S.P.E.C.I.A.L. rows
ROW0, PITCH = 178, 101   # 0.47: first card / S.P.E.C.I.A.L. row and the distance between rows (7 rows in 172..888)
COL0, COL_DX, CARD_W = 42, 829, 800   # 0.47: the two card columns over the full width
SKILL_ART = ('ba', 'ew', 'ex', 'gu', 'lp', 'me', 'mw', 're', 'sc', 'sn', 'sp', 'su', 'un', 'bg')   # SkFill order (0.45: + Big Guns)


def skill_portrait(row, index):
    # 0.44: Bald's skill paintings (art/skp_<ab>.png, 128 x 128 from img/skill/*_pp) in place of the atlas cell;
    # frame and letter key kept.
    # 0.47: 84 x 84 (were 62)
    row.image('Art', 0, 0, PIC, PIC, tex=tex('skp_' + SKILL_ART[index]), depth=2, visible=NO_VB)
    vault_boy(row)
    row.image('Edge', 0, 0, PIC, PIC, tex=tex('sk_frame'), depth=3)
    row.image('Key', 3, 60, 34, 22, tex=tex('sk_key'), depth=4, visible=NO_VB)


# 0.60 (Bald 12-31 "add option for game's vault boy perk, stats icon"): F11 "Stat pictures: Vault Boy" - the game's own
# picture of the skill / S.P.E.C.I.A.L. (its ActorValueInfo icon) in place of the painting, on a dark well. OVUM.dll
# (vbicons.h, OVUM:Icons) sets the parent's _vb (1 = shown), Vb's file and fits the drawing's visible part into Vb's
# box _bx _by _bs (a square; the drawing keeps its shape). The game draws these white: tint them as the page wants.
# The letter key (Key + Ab / Lt) hides with them: the name stands beside it and the key would cover the drawing.
NO_VB = X('<copy src="parent()" trait="_vb"/><eq>0</eq>')
VB_INK = PAPER


def vault_boy(row, x=0, y=0, size=PIC, air=7, ink=VB_INK):
    # 0.60.1: the well one step under the drawing - both at depth 2 lay in one plane and the engine drew either on top, so
    # 4..9 of 14 cards showed the dark well only (self test run 2 / 3); depth 1 has nothing else in the card's place
    row.image('VbWell', x, y, size, size, color=(12, 16, 18), depth=1, visible='_vb')
    row.image('Vb', x + air, y + air, size - 2 * air, size - 2 * air, tex=NONE, color=ink, depth=2, visible='_vb',
              _bx=x + air, _by=y + air, _bs=size - 2 * air)


def portrait(row, letter):
    # 0.43: Bald's S.P.E.C.I.A.L. paintings (art/sp_<letter>.png, 128 x 128 from img/point/<letter>.png)
    # in place of the atlas cell; frame and letter key as on the skill cards.
    row.image('Art', 0, 0, PIC, PIC, tex=tex('sp_' + letter.lower()), depth=2, visible=NO_VB)
    vault_boy(row)
    row.image('Edge', 0, 0, PIC, PIC, tex=tex('sk_frame'), depth=3)
    row.image('Key', 3, 60, 34, 22, tex=tex('sk_key'), depth=4, visible=NO_VB)


def meter(row, x, y, w, h, ink):
    row.image('Well', x, y, w, h, tex=tex('sk_track'), depth=2)
    row.image('Fill', x + 1.5, y + 1.5, fraction(w - 3), h - 3,
              tex=tex('sk_metal'), color=ink, depth=3)


def skills(L):
    kv = L.rect('Kv', 0, 0, depth=6, visible=SHOWN, _on=0, _bg=0, _bgv=0, _elg=0, _esig=0, _ecnt=0)
    kv.image('Glass', LEFT, TOP, RIGHT - LEFT, END - TOP, color=DARK, depth=1)
    # 0.46: the source colours, as on S.P.E.C.I.A.L. (Kn on the right says GOLD = 100 here). 0.47: in the sub-tab row.
    legend_keys(kv, 770)  # 0.47: clear of the Kn note on the right (PENALTY ran into it at 860)
    for i in range(14):
        # 0.45: the place comes from _col / _row (SkFill.gek sets them; these defaults = the 13-card grid of 0.44)
        extra = {'_on': 0, 'visible': SHOWN} if i == 13 else {}
        # 0.47: 2 x 7 over the full width, PITCH apart (the 13 cards of Big Guns off leave the last right slot empty)
        c = kv.rect('K%d' % i, X('<copy src="me()" trait="_col"/><mul>%d</mul><add>%d</add>' % (COL_DX, COL0)),
                    X('<copy src="me()" trait="_row"/><mul>%d</mul><add>%d</add>' % (PITCH, ROW0)),
                    depth=2, _fr=0, _tg=0, _mx=0, _col=i % 2, _row=i // 2, _base=0, _gear=0, _chem=0, _other=0,
                    _pen=0, _total=0, _eg=0, _ec=0, _eo=0, _en=0,
                    # 0.46b: OVUM:SkillFx's game numbers (Pip-Boy value, perk value, attribute part, permanent)
                    _ok=0, _shw=0, _pk=0, _ea=0, _ein=0, _ep=0, _enp=0, _rm=0, _vb=0, **extra)
        skill_portrait(c, i)
        c.text('Ab', 20, 67, font='B', justify=2, color=INK, zoom=56, visible=NO_VB)
        # 0.47: name large on the first line, the total "55 / 100" on the right of it, TAG between (x 440: clear of
        # the longest name and of a 3-digit total)
        c.text('N', 102, 8, font='B', zoom=84, color=switch('_mx', PAPER, GOLD))
        c.image('TagPlate', 440, 9, 60, 21, tex=tex('index_tab'), color=SAGE, visible='_tg', depth=4)
        c.text('Tg', 470, 15, font='B', zoom=56, justify=2, color=INK, visible='_tg')
        c.text('V', CARD_W, 6, font='B', justify=4, zoom=92, color=switch('_mx', STEEL, GOLD))
        skill_meter(c, 102, 42, CARD_W - 102, 18)
        c.text('Gv', 102, 72, font='B', zoom=60, color=MUTED)
        skill_sources(c, 158, 69)


# 0.46 (Bald 12-22 "add skill src like you did for point"): each card shows where its value comes from, as the
# S.P.E.C.I.A.L. rows do - a stacked meter (base, gear, chems, other on a 0..100 scale, the penalty as a struck band
# after the total) and a source line (Base n, then gear / chems / other / penalty, only the ones that are not 0).
# The game sets the card traits _base _gear _chem _other _pen _total (SkFill.gek from OVUM.dll OVUM:SkillFx) and the
# texts Sb Sg Sc So Sp of the source line.
SK_PARTS = ('_base', '_gear', '_chem', '_other')


def skill_span(w, *traits):
    pts = parent(traits[0]) + ''.join('<add>%s</add>' % parent(t) for t in traits[1:])
    return X(pts + '<max>0</max><div>100</div><min>1</min><mul>%g</mul>' % w)


def skill_meter(c, x, y, w, h):
    c.image('Well', x, y, w, h, tex=tex('sk_track'), depth=2)
    for i, (name, color) in enumerate((('Fill', BASE), ('Worn', GEAR), ('Aid', CHEMS), ('Misc', OTHER))):
        c.image(name, x + 1.5, y + 1.5, skill_span(w - 3, *SK_PARTS[:i + 1]), h - 3, tex=tex('sk_metal'),
                color=color, depth=6 - i, visible=X(parent(SK_PARTS[i]) + '<gt>0</gt>'))
    lost = X(parent('_pen') + '<gt>0</gt>')
    lx = X(skill_span(w - 3, '_total') + '<add>%g</add>' % (x + 1.5))
    lw = X(skill_span(w - 3, '_total', '_pen') + '<sub>%s</sub>' % skill_span(w - 3, '_total'))
    c.image('Lost', lx, y + 1.5, lw, h - 3, color=(63, 31, 26), visible=lost, depth=7)
    c.image('Strike', lx, y + h / 2 - 1.5, lw, 3, color=LOSS, visible=lost, depth=8)


def skill_sources(c, x, y):
    # 0.47 (coordinator STEP 4: "source line exactly like details()"): the S.P.E.C.I.A.L. rows' line - Base n, then an
    # icon + count for each source that is not 0, the penalty last - from the card's own traits, same count strips.
    # The strips count to 99: from 100 up (a maxed base) the game's text line Src (below) shows instead.
    largest = parent('_base') + ''.join('<max>%s</max>' % parent(t) for t in PARTS[1:])
    source_line(c, x, y, X(largest + '<lt>100</lt>'))
    info = c.rect('Src', x, y + 1, depth=4, visible=X(largest + '<gte>100</gte>'),
                  **{t: X(parent(t)) for t in SK_PARTS + ('_pen',)})
    info.text('Sb', 0, 2, color=BASE, zoom=59)
    pos = '<copy>86</copy>'
    for key, txt, trait, icon, color in (('Ig', 'Sg', '_gear', 'gear_ico_armor', GEAR),
                                          ('Ic', 'Sc', '_chem', 'gear_ico_aid', CHEMS),
                                          ('Io', 'So', '_other', 'nav_skills', OTHER)):
        show = X(parent(trait) + '<gt>0</gt>')
        info.image(key, X(pos), -3, 19, 19, tex=tex(icon), color=color, visible=show, depth=2)
        info.text(txt, X(pos + '<add>22</add>'), 2, color=color, zoom=59, visible=show)
        pos += '<add>%s<gt>0</gt><mul>68</mul></add>' % parent(trait)
    info.text('Sp', X(pos), 2, color=LOSS, zoom=59, visible=X(parent('_pen') + '<gt>0</gt>'))


ROWS, ROW_H, LIST_W = 19, 35, 600   # 0.47: 19 perk rows (were 13) in a 600-wide list; Pv _rows tells the scripts
# 0.60: F11 "Perk pictures: Vault Boy" - each row's perk picture Ic (OVUM.dll fits it into ICON_BOX at x ICON_X0, sets the
# row's _ic 1); the name moves from 17 to ICON_X1. vb_boxes.py checks every perk name of the load order still fits.
ICON_X0, ICON_BOX, ICON_X1 = 14, 29, 51


def perks(L):
    pv = L.rect('Pv', 0, 0, depth=6, visible=SHOWN, _on=0, _rows=ROWS)
    pv.image('List', LEFT, TOP, LIST_W, END - TOP, color=DARK, depth=1)
    pv.image('Head', LEFT, TOP, LIST_W, ROW_H, color=(4, 6, 9, 173), depth=2)
    pv.image('Insignia', 38, TOP + 8, 19, 19, tex=tex('stat_medal'), color=STEEL, depth=3)
    pv.text('Title', 66, TOP + 14, 'PERKS  /  TRAITS', font='B', zoom=63, color=PAPER)
    y0 = TOP + ROW_H + 3
    p = pv.repeat('P', ROWS, LEFT, y0, dy=ROW_H, depth=3,
                  visible=X('<copy src="me()" trait="_has"/>'), _has=0, _hov=0, _sel=0, _hw=LIST_W - 14, _hh=ROW_H,
                  _ic=0)
    p.image('Hot', 0, 0, LIST_W, ROW_H, color=(188, 199, 201, 35), visible='_hov', depth=1)
    p.image('Selected', 0, 0, LIST_W, ROW_H, color=(164, 174, 133, 65), visible='_sel', depth=2)
    p.image('Line', 0, ROW_H - HAIR, LIST_W, HAIR, color=RULE, depth=3)
    p.image('Mark', 0, 0, 3, ROW_H, color=SAGE, visible='_sel', depth=4)
    iy = (ROW_H - ICON_BOX) / 2
    p.image('Ic', ICON_X0, iy, ICON_BOX, ICON_BOX, tex=NONE, color=switch('_sel', STEEL, (245, 245, 220)), depth=4,
            visible='_ic', _bx=ICON_X0, _by=iy, _bs=ICON_BOX)
    p.text('N', X('<copy src="parent()" trait="_ic"/><mul>%g</mul><add>17</add>' % (ICON_X1 - 17)), 14, zoom=67,
           color=switch('_sel', STEEL, (245, 245, 220)))
    p.text('Kd', LIST_W - 16, 14.5, justify=4, zoom=55, color=switch('_sel', MUTED, SAGE))
    # 0.33 (Claude, Bald: "remove page stuff, add scroll bar"): no PREV / NEXT / page line - a scroll bar right of the
    # rows. The game sets Ps _on (more rows than fit), _ty / _th (thumb top / height in Ps units), _hov (cursor on it).
    # Press on it to jump there and drag; the wheel scrolls 3 rows.
    sh = ROWS * ROW_H
    sb = pv.rect('Ps', LEFT + LIST_W - 14, y0, depth=4, visible=X('<copy src="me()" trait="_on"/>'),
                 _on=0, _hov=0, _ty=0, _th=sh, _hw=14, _hh=sh)
    sb.image('Track', 5, 0, 4, sh, color=(195, 207, 208, 26), depth=1)
    sb.image('Th', 4, X('<copy src="parent()" trait="_ty"/>'), 6, X('<copy src="parent()" trait="_th"/>'),
             color=switch('_hov', (150, 160, 164), SAGE), depth=2)
    # 0.47: the detail pane takes the rest of the width (1038, was 944), a larger picture
    dx = LEFT + LIST_W + 20
    dw = RIGHT - dx
    d = pv.rect('Pd', dx, TOP, depth=2, _has=0, _vb=0)
    d.image('Glass', 0, 0, dw, END - TOP, color=DARK, depth=1)
    d.image('Header', 0, 0, dw, 88, color=(4, 6, 9, 151), depth=2, visible='_has')
    d.image('Line', 0, 88 - HAIR, dw, HAIR, color=RULE, depth=3, visible='_has')
    d.text('Nm', 26, 22, font='B', color=PAPER, zoom=106)
    d.text('Kd', 27, 59, color=SAGE, zoom=62)
    # 0.60: Im = the perk's picture as before (F11 "Perk pictures: O.V.U.M."); with "Vault Boy" Vb instead: the same
    # picture fitted by its drawing into the box and tinted (OVUM.dll sets _vb)
    d.image('Im', 26, 118, 256, 256, tex=NONE, depth=3,
            visible=X('<copy src="parent()" trait="_vb"/><eq>0</eq><mul><copy src="parent()" trait="_has"/></mul>'))
    d.image('Vb', 34, 126, 240, 240, tex=NONE, color=VB_INK, depth=3,
            visible=X('<copy src="parent()" trait="_vb"/><mul><copy src="parent()" trait="_has"/></mul>'),
            _bx=34, _by=126, _bs=240)
    d.text('Ds', 312, 122, color=STEEL, zoom=72, wrap=dw - 312 - 36)
    d.text('Empty', dw / 2, (END - TOP) / 2, 'Select a perk or trait', justify=2, color=MUTED, zoom=70,
           visible=X('<copy src="parent()" trait="_has"/><eq>0</eq>'))


# S.P.E.C.I.A.L. uses point counts, independent of the old ten-point _fr.
BASE = (208, 215, 199)
GEAR = (131, 208, 224)
CHEMS = (247, 193, 97)
OTHER = (193, 170, 226)
LOSS = (234, 128, 107)
PARTS = ('_base', '_gear', '_chem', '_other', '_pen')
BAR_Y = 34
BAR_X, BAR_W = 420, 1140   # 0.47: wider (was 346, 1020); the division atlas is drawn for 1020 and scaled by DIV
LAST_GRID = 60
DIV = BAR_W / 1020.0


def parent(trait):
    return '<copy src="parent()" trait="%s"/>' % trait


def strip(node, name, texture, x, y, width, height, crop_x, crop_y, color, depth=4, show='', zoom=66.666667):
    """The two atlases use native 1440p pixels. Crops are in scaled HUD units."""
    node.raw('<image name="%s"><filename>%s</filename><systemcolor>0</systemcolor>'
             '<x>%s</x><y>%s</y><width>%s</width><height>%s</height>'
             '<zoom>%s</zoom><cropx>%s</cropx><cropy>%s</cropy>'
             '<red>%d</red><green>%d</green><blue>%d</blue><alpha>255</alpha>'
             '<depth>%d</depth>%s</image>' %
             (name, tex(texture), x, y, width, height, ('%.6f' % zoom).rstrip('0').rstrip('.'), crop_x, crop_y,
              *color, depth,
              '<visible>%s</visible>' % show if show else ''))


def count(node, name, trait, x, y, color, column=0):
    # Unsigned, positive and negative columns. The game supplies numbers,
    # but the UI cannot format a numeric trait into a signed text string.
    crop = parent(trait) + '<max>0</max><min>99</min><mul>40</mul><div>3</div>'
    strip(node, name, 'sk_counts', x, y, 27, 13.3333, column * 32, crop, color,
          show=parent(trait) + '<gt>0</gt>' if column else '')


def legend_keys(view, x0, y=143):
    """the five source colours (0.47: in the sub-tab row y 128..168, from x0)"""
    for i, (dx, label, color) in enumerate(((0, 'BASE', BASE), (119, 'GEAR', GEAR), (238, 'CHEMS', CHEMS),
                                           (370, 'OTHER', OTHER), (503, 'PENALTY', LOSS))):
        view.image('Swatch%d' % i, x0 + dx, y, 19, 9, color=color, depth=3)
        view.text('Code%d' % i, x0 + dx + 28, y, label, font='B', zoom=58, color=color)


def legend(sv):
    scale = sv.rect('RangeKey', 880, 141, depth=4, _value=X(parent('_scale')),
                    visible=X(parent('_scale') + '<lt>100</lt>'))
    scale.text('Caption', 0, 2, 'SCALE   0 -', font='B', color=MUTED, zoom=57)
    count(scale, 'Units', '_value', 78, 0, MUTED)
    legend_keys(sv, 1057)


def details(q):
    # Very large values use the game's unabridged base and net-change note.
    largest = parent('_base') + ''.join('<max>%s</max>' % parent(t) for t in PARTS[1:])
    q.text('Nt', 104, 59, color=MUTED, zoom=58, visible=X(largest + '<gte>100</gte>'))
    source_line(q, 104, 56, X(largest + '<lt>100</lt>'))


def source_line(q, x, y, visible):
    """0.47: details()' line, shared by the S.P.E.C.I.A.L. rows and the skill cards (rect Sources)"""
    info = q.rect('Sources', x, y, visible=visible, **{t: X(parent(t)) for t in PARTS})
    info.text('Label', 0, 3, 'Base', zoom=59, color=BASE)
    count(info, 'Permanent', '_base', 36, 0, BASE)
    # Pack the active sources left to right. Reserve space for two-digit bonuses.
    pos = '<copy>65</copy>'
    for key, trait, icon, color in (('Worn', '_gear', 'gear_ico_armor', GEAR),
                                     ('Aid', '_chem', 'gear_ico_aid', CHEMS),
                                     ('Misc', '_other', 'nav_skills', OTHER)):
        info.image(key, X(pos), -3, 19, 19, tex=tex(icon), color=color,
                   visible=X(parent(trait) + '<gt>0</gt>'))
        count(info, key + 'Pts', trait, pos + '<add>22</add>', 0, color, 1)
        pos += '<add>%s<gt>0</gt><mul>54</mul></add>' % parent(trait)
    count(info, 'Deduction', '_pen', pos, 0, LOSS, 2)


def span(*traits):
    points = parent(traits[0]) + ''.join('<add>%s</add>' % parent(t) for t in traits[1:])
    return X(points + '<max>0</max><div>%s<max>10</max></div><min>1</min><mul>%d</mul>'
             % (parent('_span'), BAR_W))


def points(q):
    # Draw cumulative widths from the same origin so adjacent fills share a
    # pixel boundary. A separate loss band replaces the tail after _total.
    q.image('Rail', BAR_X, BAR_Y, BAR_W, 16, color=(115, 125, 125, 53))
    layers = (('Permanent', BASE), ('Equipment', GEAR), ('Consumables', CHEMS), ('Extra', OTHER))
    for i, (name, color) in enumerate(layers):
        q.image(name, BAR_X, BAR_Y, span(*PARTS[:i + 1]), 16, tex=tex('sk_metal'), color=color,
                depth=5 - i, visible=X(parent(PARTS[i]) + '<gt>0</gt>'))
    lost_x = X(span('_total') + '<add>%d</add>' % BAR_X)
    lost_w = X(span('_total', '_pen') + '<sub>%s</sub>' % span('_total'))
    lost = X(parent('_pen') + '<gt>0</gt>')
    q.image('Lost', lost_x, BAR_Y, lost_w, 16, color=(63, 31, 26), visible=lost, depth=6)
    q.image('Strike', lost_x, BAR_Y + 6.5, lost_w, 3, color=LOSS, visible=lost, depth=7)
    # Each mask spans a whole row, with wider cuts at multiples of five.
    # At very high scales the fill stays proportional without tiny slivers.
    grid = q.rect('Cuts', BAR_X, BAR_Y + 8 - 12 * DIV, depth=8, visible=X(parent('_span') + '<lte>%d</lte>' % LAST_GRID),
                  _cells=X(parent('_span')))
    offset = parent('_cells') + '<max>10</max><sub>10</sub><div>5</div><mul>%g</mul>' % (24 * DIV)
    strip(grid, 'Divisions', 'sk_divisions', 0, 0, BAR_W, 24 * DIV, 0, offset, (255, 255, 255), zoom=66.666667 * DIV)


def special(L):
    # 0.38: _scale (shared by the seven rows) and per row _base _gear _chem _other _pen _total - set by the game
    # (SkFill.gek), see the CONTRACT; the _e* / _rm / _esig / _ecnt / _elg / _sdone traits are its working values.
    sv = L.rect('Sv', 0, 0, depth=6, visible=SHOWN, _on=0, _scale=10, _esig=0, _ecnt=0, _elg=0, _sdone=0)
    sv.image('Glass', LEFT, TOP, RIGHT - LEFT, END - TOP, color=DARK, depth=1)
    legend(sv)
    for i, letter in enumerate('SPECIAL'):
        q = sv.rect('Q%d' % i, COL0, ROW0 + i * PITCH, depth=2, _fr=0, _base=0, _gear=0, _chem=0, _other=0, _pen=0,
                    _total=0, _perk=0, _eg=0, _ec=0, _eo=0, _en=0, _ep=0, _enp=0, _ok=0, _shw=0, _rm=0, _span=X(parent('_scale')))

        # 0.47: seven rows over the full height (PITCH apart), 84 x 84 portraits, wider bars
        portrait(q.rect('Portrait', 0, 0, depth=1, _vb=0), letter)
        q.text('Lt', 20, 67, letter, font='B', justify=2, color=INK, zoom=60,
               visible=X('<copy src="sibling(Portrait)" trait="_vb"/><eq>0</eq>'))
        q.text('N', 104, 14, font='B', color=PAPER, zoom=92)
        details(q)
        points(q)
        q.text('V', RIGHT - 24 - COL0, 24, font='B', justify=4, color=PAPER, zoom=120)


def build():
    L = Look('skills')
    level(L)
    tabs(L)
    skills(L)
    perks(L)
    special(L)
    return L
