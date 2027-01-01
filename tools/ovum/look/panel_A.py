"""O.V.U.M. panel frame - look A.  THIS IS A LOOK FILE: ChatGPT owns it (layout, colours, fonts, pictures).

The frame every page sits in: the screen behind the panel, the frosted glass, the plate, the strip with the seven page
tabs at the top of the screen, the footer with the key hint and the two buttons. The pages themselves (OVERALL =
overall_A.py, ...) are drawn over it.
Run `python3 make.py` after editing (then `python3 check.py` and `python3 preview.py`). API: see looklib.py's top.
Units: HUD units (960 = screen height). 0.46 (Bald 12-22 "cover the whole screen with o.v.u.m", "remove the top bar",
"the navbar, for now there is gap, remove it"): the panel IS the screen, 1706 x 960 = 16:9, x / y from its top left.
On a wider screen the panel stands in the middle; what should run from edge to edge takes x = SX and width = SW (the
panel's traits _sx / _sw, set when O.V.U.M. opens). Tab strip y 0 .. 40, pages y 52 .. 888, footer y 900 .. 960.
Page roots are at depth 12 in the panel: keep the frame's plates below 12 (text and thin lines over the pages are fine,
e.g. depth 20 / 30).

CONTRACT (check.py enforces it) - the game's scripts write into these tiles, so keep their NAMES, KINDS and the listed
children / traits; colour, font, zoom, depth, pictures are yours, positions where not fixed below:
  Pl    image  0.46: the plate, whole screen like Dim (the game sets its x / y / width / height: give it 0, 0, 0, 0).
  Dim   image  covers the whole screen (the game sets its x / y / width / height when O.V.U.M. opens: give it
               0, 0, 0, 0). Its colour darkens what is under it - the glass too when Dim's depth is above Gl's. It is
               also what remains if there is no glass picture (Gl hidden).
  Gl    image  the FROSTED GLASS: OVUM.dll puts the live game picture (taken before the HUD and menus are drawn,
               blurred) into it every frame while O.V.U.M. is open. Whole screen like Dim (x / y / width / height
               set by the game). Keep texture FORESKIN\\white.dds and visible='_glok' (on once the DLL has a picture).
               Its colour tints the picture (255, 255, 255 = as is; lower = darker). Trait _glr = how frosted:
               1 (light) .. 6 (very), default 3.
  T0..T6 rect  page tabs, FIXED place and click area 160 x 40, side by side with no gap, all y 0: T5 OVERALL x 0,
               T0 GEAR x 160, T1 HEALTH x 320, T2 SKILLS x 480, T4 MAP x 640, T3 TASKS x 800, T6 DATA x 960 (0.57: the
               stock Pip-Boy's notes, challenges and radio). Traits _act (this page) and _hov (cursor on it) - scripts
               set them (children free).
  B1    rect   CLOSE button, FIXED x 1522 y 912, click area 160 x 36, trait _hov.
  B0    rect   STOCK PIP-BOY button, FIXED x 1270 y 912, click area 240 x 36, trait _hov.
  N     text   "<name>    LEVEL <n>" (written when O.V.U.M. opens; 0.46: hidden, the title bar is gone).
  C     text   the page text of a tab without a page of its own (written by the tab script; keep it under the tabs).
  Hint  text   the key hint of the page (written by the tab script).
Anything else (plates, lines, pictures, labels) you may add, move or remove freely.
"""
from looklib import Look, X

OV = 'FORESKIN\\Addons\\OVUM\\'
W, H = 1706, 960
NAV, FOOT = 40, 900         # the tab strip's height, the footer's top
GLASS = (250, 250, 248)
DIM = (2, 3, 5, 66)
PLATE = (6, 8, 10, 76)
TYPE = (226, 230, 230)
SUBTLE = (185, 193, 194)
INK = (29, 37, 52)
RULE = (204, 212, 216, 49)
HAIR = 2 / 3
# edge to edge on every screen: the screen's left edge and width in panel units (0 and 1706.67 at 16:9)
SX = X('<copy src="parent()" trait="_sx"/>')
SW = X('<copy src="parent()" trait="_sw"/>')

# Script ID, physical slot, text, optical width of the Bender label.
TABS = ((5, 0, 'OVERALL', 78), (0, 1, 'GEAR', 46), (1, 2, 'HEALTH', 68),
        (2, 3, 'SKILLS', 60), (4, 4, 'MAP', 40), (3, 5, 'TASKS', 57), (6, 6, 'DATA', 46))


def glass(L):
    # Live blurred world first.
    L.image('Gl', 0, 0, 0, 0, color=GLASS, depth=.5, visible='_glok', _glr=3)
    L.image('Dim', 0, 0, 0, 0, color=DIM, depth=.8)
    # 0.37d (Claude, Bald 12-20 16:57 picked remove): no Lens - the fixed pane_light reflection over the whole screen
    # read as a second, unmoving layer of glass beside the live one. Only the live glass (Gl) is left.
    L.image('Pl', 0, 0, 0, 0, color=PLATE, depth=1)
    L.image('Fb', SX, FOOT, SW, H - FOOT, color=(5, 7, 11, 74), depth=3)
    L.image('Fl', SX, FOOT, SW, HAIR, color=RULE, depth=4)


def masthead(L):
    # 0.46: the O.V.U.M. title bar is gone (Bald: "remove the top bar that display the o.v.u.m"). N stays for the
    # scripts (Open.gek writes it), hidden.
    L.text('N', W - 24, 16, '-', justify=4, color=TYPE, zoom=78, visible=0)
    L.text('C', 40, 74, '-', color=TYPE, wrap=W - 100)


# 0.35 (Bald: "bank has how the btn done, look it" / "yes, ofc, use it"): the tabs are built like B.A.N.K.'s buttons.
# Each tab is a slanted cell (a parallelogram leaning 21 units over its 40 height, bottom edge further right), centred
# on its click area: top edge -10.5 .. TW - 10.5, bottom edge 10.5 .. TW + 10.5. The first tab (OVERALL) has a straight
# left edge at 0. Pieces: Body (a plain rect between the slants), LW (tab_cut_l = B.A.N.K.'s cut_r, top-right triangle)
# and RW (tab_cut_r = cut_bl, bottom-left triangle), all three tinted by the tab's _act (0.36: B.A.N.K.'s metal, below).
# Hover: the same three pieces in faint white while _hov is 1 and _act is 0.
# (The 0.33b blade_* plates and whiten.py are no longer used; their art files stay in art/.)
SLANT = 21
# 0.46 (Bald 12-22 with a crop of EFT's bar): one metal strip from edge to edge, the tabs in it one after the other -
# a tab's right slant and the next tab's left slant fill the same 21 units, so there is no gap, only one thin dark
# line between two tabs. The proportions (label + picture about two thirds of a tab) are the crop's too.
TW = 160
# 0.36 (Bald: "bank's navbar not pure white tho, also change ovum for that"): the tabs are B.A.N.K.'s BUY / SELL
# metal (gen_frame.py classic_controls(), metal(part)): SILVER when picked, IRON when not, both opaque. Face = MID,
# Crown = TOP over the top half through polish, Foot = BASE over the bottom half through reflect (the slants through
# the half-height slant masks tab_crown_* / tab_foot_*), Lip = EDGE.
IRON = dict(TOP=(0x34, 0x37, 0x39), MID=(0x25, 0x28, 0x29), BASE=(0x16, 0x18, 0x19), EDGE=(0x45, 0x49, 0x4C))
SILVER = dict(TOP=(0xEA, 0xEC, 0xEB), MID=(0xC2, 0xC5, 0xC4), BASE=(0x8C, 0x90, 0x8F), EDGE=(0xFB, 0xFC, 0xFC))
SEAM = (7, 8, 9, 255)       # the line between two tabs and under the strip
PAPER = (0xDD, 0xDF, 0xDB)
KEY_INK = (0x1A, 0x1B, 0x1C)
HOVER = (245, 246, 240, 26)
NOT_ACT = X('<copy src="parent()" trait="_act"/><eq>0</eq>')
HOV_ONLY = X('<copy src="parent()" trait="_hov"/><gt src="parent()" trait="_act"/>')


def by_act(off, on=(255, 255, 255, 255)):
    """colour that is `off` while the parent tab is not picked and `on` while it is (_act 1)"""
    return X(''.join('<%s><copy src="parent()" trait="_act"/><mul>%d</mul><add>%d</add></%s>' % (c, b - a, a, c)
                     for c, a, b in zip(('red', 'green', 'blue', 'alpha'), off, on)))


def metal(part, alpha=255):
    return by_act(IRON[part] + (alpha,), SILVER[part] + (alpha,))


def cell(t, prefix, first, colour, depth, visible=None, y=0, h=NAV, body='', lw='tab_cut_l', rw='tab_cut_r'):
    """the slanted cell (or its top / bottom half): Body rect + LW / RW slant masks (no LW on the first tab, whose
    left edge is straight). body = the Body's texture ('' = plain), lw / rw = the slant masks."""
    half = SLANT / 2
    left = 0 if first else half
    kw = {'tex': OV + body + '.dds'} if body else {}
    t.image(prefix + 'Body', left, y, TW - half - left, h, color=colour, depth=depth, visible=visible, **kw)
    if not first:
        t.image(prefix + 'LW', -half, y, SLANT, h, tex=OV + lw + '.dds', color=colour, depth=depth,
                visible=visible)
    t.image(prefix + 'RW', TW - half, y, SLANT, h, tex=OV + rw + '.dds', color=colour, depth=depth,
            visible=visible)


def navigation(L):
    half = SLANT / 2
    # the strip the tabs lie in, the same dark metal
    L.image('Nb', SX, 0, SW, NAV, color=IRON['MID'], depth=4.2)
    L.image('NbC', SX, 0, SW, NAV / 2, tex=OV + 'tab_polish.dds', color=IRON['TOP'], depth=4.4)
    L.image('NbF', SX, NAV / 2, SW, NAV / 2, tex=OV + 'tab_reflect.dds', color=IRON['BASE'], depth=4.4)
    L.image('NbL', SX, 0, SW, 1, color=IRON['EDGE'], depth=4.6)
    L.image('Tl', SX, NAV, SW, 1, color=SEAM, depth=4.6)
    L.image('Tg', SX, NAV + 1, SW, HAIR, color=RULE, depth=4.6)
    for i, slot, label, width in TABS:
        first = slot == 0
        t = L.rect('T%d' % i, TW * slot, 0, depth=5, _act=0, _hov=0)
        icon = OV + 'nav_' + label.lower() + '.dds'
        cx = TW / 2
        cell(t, '', first, metal('MID'), 1)
        cell(t, 'Cr', first, metal('TOP'), 1.4, h=20, body='tab_polish', lw='tab_crown_l', rw='tab_crown_r')
        cell(t, 'Ft', first, metal('BASE'), 1.4, y=20, h=20, body='tab_reflect', lw='tab_foot_l', rw='tab_foot_r')
        # 0.55 (Bald: "bit of box white at nav bar"): the lip stops short of the slants, the seam covers its ends
        t.image('Lip', 0 if first else 1 - half, 0, TW - half - .5 if first else TW - 1.5, 1, color=metal('EDGE'), depth=1.8)
        cell(t, 'Hv', first, HOVER, 2, HOV_ONLY)
        # the one line between this tab and the next, over both
        t.image('Gn', TW - half - 3, -2, SLANT + 6, NAV + 2, tex=OV + 'tab_seam.dds', color=SEAM, depth=2.4)
        for suffix, tint, z, vis in (('', PAPER, 3, NOT_ACT), ('On', KEY_INK, 5, '_act')):
            t.image('Pic' + suffix, cx - (width + 31) / 2, 8, 24, 24,
                    tex=icon, color=tint, depth=z, visible=vis)
            t.text('L' + suffix, cx + 15.5, 16, label, font='B', justify=2,
                   color=tint, zoom=76, depth=z, visible=vis)


def controls(L):
    L.text('Hint', 24, FOOT + 27, 'TAB  CLOSE   /   HOLD TAB  LIGHT   /   ESC  CLOSE',
           color=SUBTLE, zoom=66)
    y = H - 48
    L.image('Split', W - 190, y + 8, HAIR, 20, color=(195, 201, 208, 92), depth=5)
    for name, x, w, label in (('B1', W - 184, 160, 'CLOSE'), ('B0', W - 436, 240, 'STOCK PIP-BOY')):
        b = L.rect(name, x, y, depth=5, _hov=0)
        # 0.57 (Bald 12-29 "this one hover can be block shape"): a plain block, not the slanted blade
        b.image('Hot', 0, 0, w, 36, color=(192, 206, 214, 34), depth=1, visible='_hov')
        b.image('HotL', 0, 36 - 1.4, w, 1.4, color=(214, 220, 190, 170), depth=2, visible='_hov')
        b.text('L', w / 2, 14, label, justify=2, color=TYPE, zoom=78)


def build():
    L = Look('panel')
    glass(L)
    masthead(L)
    navigation(L)
    controls(L)
    return L
